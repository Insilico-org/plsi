"""`plsi weekly`: the weekly report, built from what is already stored and sent even when the user said nothing.

Code computes the week: per wearable measure (its primary source, else the source with the most days) this week's
mean, last week's, the usual week (the mean of the WEEKLY_HISTORY_WEEKS weekly means before this week) and how far
this week sits from it in standard deviations of those weeks (`WeeklyTrend`); the results recorded in the last
WEEKLY_NEW_DAYS days with the reading before each; daily charts with weekly averages. The hub adds its own blocks
(`--add`: what the week means, the longevity outlook, the news, an invitation) and writes the message; code never
interprets. Written to `<instance>/reports/weekly-<last day>.html`, rewritten when run again for the same week."""

from __future__ import annotations

from datetime import date, timedelta
from operator import itemgetter
from statistics import fmean, pstdev
from typing import Any

from plsi import clock, files
from plsi.errors import ValidationError
from plsi.hlt import account as hlt_account
from plsi.life import wearables
from plsi.life.store import EventStore
from plsi.map import mapper
from plsi.models import parse
from plsi.paths import reports_dir
from plsi.report import Block, DashboardPayload, Tab, kv, map_labels, record_blocks, render, series_name, table
from plsi.reports import attention, lifespan, markers, rewind
from plsi.reports import research as research_week
from plsi.reports.measures import coordinate_labels, daily_measures, measure_label, week_from
from plsi.team import show as team_show
from plsi.tuning import (WEEKLY_BREAK_MIN_DAYS, WEEKLY_BREAK_SD, WEEKLY_CHART_DAYS, WEEKLY_HISTORY_WEEKS,
                         WEEKLY_MIN_CHANGE_PCT, WEEKLY_MIN_WEEKS, WEEKLY_NEW_DAYS, WEEKLY_SHIFT_SD)
from plsi.vocab import AlertLevel, BlockIcon, BlockType, WeeklyTrend

_TREND_WORDS = {WeeklyTrend.STEADY: "as usual", WeeklyTrend.HIGHER: "higher than usual",
                WeeklyTrend.LOWER: "lower than usual", WeeklyTrend.BROKE_HIGH: "well above its trend",
                WeeklyTrend.BROKE_LOW: "well below its trend", WeeklyTrend.TOO_NEW: "too new to compare"}
_TREND_LEVEL = {WeeklyTrend.BROKE_HIGH: AlertLevel.WATCH, WeeklyTrend.BROKE_LOW: AlertLevel.WATCH}


def _week_mean(days: dict[date, float], last: date) -> float | None:
    values = [v for d, v in days.items() if week_from(last) <= d <= last]
    return fmean(values) if values else None


def _measure(metric: str, name: str, unit: str, days: dict[date, float], end: date) -> dict[str, Any] | None:
    this = _week_mean(days, end)
    if this is None:
        return None
    earlier = [m for k in range(1, WEEKLY_HISTORY_WEEKS + 1) if (m := _week_mean(days, end - timedelta(weeks=k))) is not None]
    usual = fmean(earlier) if earlier else None
    trend = WeeklyTrend.TOO_NEW
    z = None
    counted = sum(week_from(end) <= d <= end for d in days)
    if usual is not None and len(earlier) >= WEEKLY_MIN_WEEKS:
        sd = pstdev(earlier)
        z = (this - usual) / sd if sd > 0 else 0.0
        big = usual != 0 and abs(this - usual) / abs(usual) * 100 >= WEEKLY_MIN_CHANGE_PCT
        broke = big and counted >= WEEKLY_BREAK_MIN_DAYS
        trend = (WeeklyTrend.STEADY if not big
                 else WeeklyTrend.BROKE_HIGH if broke and z >= WEEKLY_BREAK_SD
                 else WeeklyTrend.BROKE_LOW if broke and z <= -WEEKLY_BREAK_SD
                 else WeeklyTrend.HIGHER if z >= WEEKLY_SHIFT_SD else WeeklyTrend.LOWER if z <= -WEEKLY_SHIFT_SD
                 else WeeklyTrend.STEADY)
    last = _week_mean(days, end - timedelta(weeks=1))
    return {"metric": metric, "label": name, "unit": unit, "this_week": round(this, 2),
            "days_this_week": counted,
            "last_week": None if last is None else round(last, 2), "usual": None if usual is None else round(usual, 2),
            "weeks_behind_usual": len(earlier), "change_vs_usual_pct": round((this - usual) / usual * 100, 1) if usual else None,
            "sd_from_usual": None if z is None else round(z, 2), "trend": trend.value}


def _new_results(instance: str, end: date) -> list[dict[str, Any]]:
    """Each value recorded in the last WEEKLY_NEW_DAYS days, with the reading before it."""
    since = end - timedelta(days=WEEKLY_NEW_DAYS - 1)
    out = []
    for state in mapper.latest_states(instance):
        labels = map_labels(instance, state)[1]
        for cid, cv in state.coordinates.items():
            if not isinstance(cv.value, (int, float)) or cv.observed_at is None or cv.observed_at.date() < since:
                continue
            before = [p for p in cv.series if p.t < cv.observed_at]
            out.append({"label": measure_label(cid, labels), "value": cv.value, "unit": cv.unit or "",
                        "date": cv.observed_at.date().isoformat(),
                        "before": before[-1].value if before else None,
                        "before_date": before[-1].t.date().isoformat() if before else None})
    return sorted(out, key=itemgetter("date", "label"), reverse=True)


def _fmt(value: float | None, unit: str = "") -> str:
    """Numbers as people read them: 11,559 steps, 6.9 h, 54.8 bpm."""
    if value is None:
        return "-"
    text = f"{round(value):,}" if abs(value) >= 1000 else f"{round(value, 1):g}"
    return text + (f" {unit}" if unit else "")


def _attention_block(points: dict[str, Any]) -> Block | None:
    """The days that stood out and the days a tracker sent nothing, as facts; the hub says what they mean."""
    rows = [[f"{date.fromisoformat(o['date']):%a %d %b}", o["label"], _fmt(o["value"], o["unit"]), _fmt(o["usual"], o["unit"])]
            for o in points["outliers"]]
    rows += [[", ".join(f"{date.fromisoformat(d):%a %d}" for d in w["days"]), f"{wearables.kind(w['source']).capitalize()} not worn", "no data", "-"]
             for w in points["not_worn"]]
    return table("Days that stood out", ["Day", "Measure", "Value", "Your usual day"], rows, BlockIcon.ALERT) if rows else None


def _week_blocks(measures: list[dict[str, Any]], series: dict[str, tuple[str, dict[date, float]]], end: date,
                 results: list[dict[str, Any]], points: dict[str, Any]) -> list[Block]:
    blocks = [b for b in [_attention_block(points)] if b]
    if measures:
        rows = [[m["label"], _fmt(m["this_week"], m["unit"]), _fmt(m["last_week"], m["unit"]), _fmt(m["usual"], m["unit"]),
                 {"text": _TREND_WORDS[WeeklyTrend(m["trend"])], **({"level": _TREND_LEVEL[WeeklyTrend(m["trend"])].value}
                                                                    if WeeklyTrend(m["trend"]) in _TREND_LEVEL else {})}]
                for m in measures]
        blocks.append(table("This week at a glance", ["Measure", "This week", "Last week", "Your usual week", "Compared with usual"],
                            rows, BlockIcon.DEVICE))
        moved = [{"label": m["label"], "value": m["change_vs_usual_pct"]} for m in measures if m["change_vs_usual_pct"] is not None]
        if moved:
            blocks.append(Block(type=BlockType.BARS, title="Change from your usual week", icon=BlockIcon.TREND,
                                data={"unit": "%", "left": "lower than usual", "right": "higher than usual", "good": "neutral",
                                      "items": moved}))
        start = end - timedelta(days=WEEKLY_CHART_DAYS - 1)
        charts = []
        for m in measures:
            unit, days = series[m["metric"]]
            shown = sorted((d, v) for d, v in days.items() if start <= d <= end)
            weekly = [(end - timedelta(weeks=k), w) for k in range(WEEKLY_CHART_DAYS // 7, -1, -1)
                      if (w := _week_mean(days, end - timedelta(weeks=k))) is not None]
            name = series_name(m["label"])
            charts.append({"name": f"{name}: daily", "unit": unit, "points": [{"t": d.isoformat(), "v": round(v, 2)} for d, v in shown]})
            charts.append({"name": f"{name}: weekly average", "unit": unit, "points": [{"t": d.isoformat(), "v": round(v, 2)} for d, v in weekly]})
        blocks.append(Block(type=BlockType.TIMESERIES, title=f"The last {WEEKLY_CHART_DAYS} days", icon=BlockIcon.TREND,
                            data={"series": charts}))
    if results:
        rows = [[r["label"], _fmt(r["value"], r["unit"]), r["date"],
                 "-" if r["before"] is None else f'{_fmt(r["before"], r["unit"])} ({r["before_date"]})'] for r in results]
        blocks.append(table("New results this week", ["Measure", "Result", "Date", "Before"], rows, BlockIcon.LAB))
    return blocks


def weekly(instance: str, add: str | None = None) -> dict[str, Any]:
    """`plsi weekly --instance N [--add blocks.json]`: the week ending yesterday (UTC). Writes the report and returns
    {path, week, measures, new_results, stale, attention (`plsi.reports.attention`: not_worn, outliers, checkup), lifespan
    (`plsi lifespan show`), markers (`plsi markers show`), research (`plsi.reports.research`, with the HLT sends),
    invitations_off (the weekly invitations the user turned off, `plsi team set --invitation-off`), rewind
    (in the Rewind season, `rewind.season`: {year, gaps it would miss, offer: the Rewind is offered now}; else None),
    empty};
    `--add` is a JSON list of dashboard blocks placed right
    after the week's header, in the order given."""
    end = clock.now().date() - timedelta(days=1)
    extra = _added(add) if add else []
    series = daily_measures(instance)
    names = coordinate_labels(instance)
    measures = [m for metric, (unit, days) in series.items()
                if (m := _measure(metric, measure_label(metric, names), unit, days, end)) is not None]
    results = _new_results(instance, end)
    points = {"not_worn": attention.not_worn(instance, end),
              "outliers": attention.outliers(series, {m: measure_label(m, names) for m in series}, end),
              "checkup": attention.checkup(instance, clock.now().date())}
    stale = wearables.status(instance, clock.now().date())["stale"] if series else []
    week = {"from": week_from(end).isoformat(), "to": end.isoformat()}
    span = f'{week_from(end):%d %b} to {end:%d %b %Y}'
    head = kv(None, [("Week", span), ("Measures tracked", len(measures)),
                     ("New results", len(results))], BlockIcon.PATIENT)
    record = record_blocks(instance)
    life = lifespan.show(instance)
    ahead = markers.show(instance)
    research = {**research_week.week(end), "hlt": research_week.hlt_sent(hlt_account.load(instance), end)}
    doc = DashboardPayload(
        title="Your week with PLSI", subject_id=EventStore(instance).subject.subject_id, generated_at=clock.now(),
        blocks=[head, *extra, *lifespan.blocks(life), *markers.blocks(ahead), *research_week.blocks(research)],
        tabs=[Tab(id="week", title="This week", blocks=_week_blocks(measures, series, end, results, points) or [
                  Block(type=BlockType.MARKDOWN, data={"text": "No new measurements this week."})])]
             + ([Tab(id="record", title="Your record", blocks=record)] if record else []))
    path = reports_dir(instance) / f"weekly-{end.isoformat()}.html"
    files.atomic_write_text(path, render(doc), private=True)
    return {"path": str(path), "week": week, "measures": measures, "new_results": results, "stale": stale,
            "attention": points, "lifespan": life,
            "markers": ahead["markers"], "research": research,
            "invitations_off": team_show()["team"].get("invitations_off") or [],
            "rewind": rewind.season(instance, clock.now().date()),
            "empty": not (measures or results or record)}


def _added(add: str) -> list[Block]:
    blocks = files.load_json(add)
    if not isinstance(blocks, list):
        raise ValidationError("--add is a JSON list of dashboard blocks", code="BAD_JSON")
    return [parse(Block, b, "--add block") for b in blocks]
