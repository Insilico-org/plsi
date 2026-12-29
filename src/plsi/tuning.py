"""The numbers PLSI's behaviour is tuned by, outside research (plsi.research.tuning): change them here, never in the
module that uses them."""

from __future__ import annotations

from datetime import timedelta

# Setup timing (plsi.feedback): a longer gap between two marks is a pause, and only this much of it counts as time
# on the stage.
IDLE_GAP_MIN = 60

# Monthly means (plsi.life.daily, plsi.life.meals): the fewest days, or nights, a calendar month rests on.
MONTH_MIN_DAYS = 15

# The wearable store (plsi.life.wearables): a source with no day for longer than this has stopped syncing; the days
# before the last one that make the user's usual value.
STALE_DAYS = 3
USUAL_DAYS = 28

# Reconcile at ingest (plsi.life.reconcile): a stated value this close to a document's value of the same test is
# that value.
STATED_WINDOW = timedelta(days=31)

# Apple Health medications (plsi.life.importers): a read this many days long or longer shows which weekdays a
# schedule covers.
APPLE_WEEKDAYS_FROM = 14

# Methylation clocks (plsi.doctor, plsi.clockenv): one pip or uv install, the packages being large; one clocks run,
# which loads its imputation references.
PIP_TIMEOUT_S = 1800
CLOCKS_RUN_TIMEOUT_S = 900

# The weekly report (plsi.reports.weekly): the weeks before this one that make a measure's usual week, the fewest of them a
# trend needs, how many standard deviations of those weeks are "higher or lower than usual" and "broke its trend",
# the days of daily values charted, and how recent a result is "new this week".
WEEKLY_HISTORY_WEEKS = 12
WEEKLY_MIN_WEEKS = 4
WEEKLY_SHIFT_SD = 1.0
WEEKLY_BREAK_SD = 2.0
WEEKLY_BREAK_MIN_DAYS = 4  # a week with fewer days of a measure can be higher or lower, never a broken trend
WEEKLY_MIN_CHANGE_PCT = 5.0  # under this change from the usual week a measure is steady, however tight its spread
WEEKLY_CHART_DAYS = 90
WEEKLY_NEW_DAYS = 7
# Apple Health sleep (plsi.life.apple): asleep segments at most SLEEP_GAP_MIN apart are one session; a session of
# SLEEP_MAIN_MIN or more is the night, a shorter one a nap.
SLEEP_GAP_MIN = 60
SLEEP_MAIN_MIN = 90
# Attention points (plsi.reports.attention): a day this far (standard deviations of the daily values in the OUTLIER_BASE_DAYS
# before the week, at least OUTLIER_MIN_DAYS of them) from usual stands out; a tracker is "not worn" on a day of the
# week it sent nothing, if it sent something in the WORN_BASE_DAYS before; a checkup is due when the newest clinical
# result is CHECKUP_DUE_MONTHS old.
OUTLIER_SD = 2.5
OUTLIER_BASE_DAYS = 90
OUTLIER_MIN_DAYS = 14
WORN_BASE_DAYS = 28
CHECKUP_DUE_MONTHS = 12
# The year-end Rewind (plsi.reports.rewind): a tracker's month with fewer days than this is a gap worth filling.
WORKBOOK_MAX_BYTES = 200_000_000  # a user's workbook unpacking to more is refused (a zip bomb, or not a health record)
REWIND_MONTH_DAYS = 20
REWIND_NUDGE_FROM = (12, 1)  # (month, day): weekly reports list what the coming Rewind would miss from here
REWIND_OFFER_FROM = (12, 15)  # the Rewind itself is offered from here
REWIND_SEASON_END = (1, 15)  # ... until the Rewind season ends
REWIND_STEP_M = 0.75  # an average stride, for "about 1,000 km"
# The expected total lifespan by month (plsi.reports.lifespan): the furthest a month may sit from the average person of the
# same age and sex, the gap between the model's number and Nostradamus's final one that needs a note, and the most
# months one `plsi lifespan inputs` hands over (newest first; the rest come next time).
LIFESPAN_MAX_YEARS = 20
LIFESPAN_NOTE_YEARS = 1.0
LIFESPAN_BATCH_MONTHS = 24
# Lab results projected to today and a year ahead (plsi.reports.markers): only tests measured in the last
# MARKERS_MAX_AGE_DAYS (older ones are for the checkup nudge, not a guess); a projection is redone after
# MARKERS_REFRESH_DAYS or when a newer result comes; the results and the months of daily life handed over.
MARKERS_MAX_AGE_DAYS = 3 * 365
MARKERS_REFRESH_DAYS = 30
MARKERS_HISTORY = 6
MARKERS_LIFE_MONTHS = 12
# The doctor's workbook (plsi.reports.tracker): energy per gram of each macronutrient the diet map keeps, and the energy of
# one standard drink (14 g of alcohol at 7 kcal/g); a day's energy beyond its macronutrients is read as alcohol.
KCAL_PER_GRAM = {"carbohydrate_intake": 4, "protein_intake": 4, "fat_intake": 9}
KCAL_PER_STD_DRINK = 98
SHOWN_IN_HOURS_MIN = 120  # a daily total in minutes averaging this or more (sleep) is shown in hours
LIFESPAN_MAX_FACTORS = 8  # the factors a judged month names at most
LIFESPAN_JUDGED_SHOWN = 3  # the judged months `plsi lifespan inputs` hands back for consistency
LIFESPAN_CHANGE_SAID_YEARS = 0.3  # a change in expected lifespan smaller than this is "about the same"
LIFESPAN_FEW_MONTHS_YEARS = 0.75  # a span shorter than this is said as "a few months"
WPP_MAX_AGE = 100  # the UN life tables' last single age: older people are not compared with their birth cohort
AGE_GAP_MAX_YEARS = 30  # "ages like an N-year-old" is searched this many years either side of the user's age
AGE_GAP_STEPS = 40  # bisection steps for that search (30 / 2**40: far below the 0.1 year it is rounded to)
MARKERS_AHEAD_DAYS = 365  # lab results are projected this far past their newest result
