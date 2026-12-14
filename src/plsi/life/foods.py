"""A meal's nutrients from the portions the user gave, by USDA FoodData Central (public domain, per 100 g), so a meal
logged without a label or an app still reaches the diet map: `plsi meals food` finds the food, `plsi meals compute`
scales its nutrients to the grams and writes the meal with basis `computed`. Nothing is estimated: no portion, no
nutrients."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from pydantic import Field

from plsi import errors, files, keys, net, references
from plsi.errors import ValidationError
from plsi.models import Model, parse

REF = "fooddata_central"
DATA_TYPES = "Foundation,SR Legacy,Survey (FNDDS)"  # generic foods and mixed dishes; a branded food has its own label
# diet map coordinate -> FoodData Central nutrient numbers in order of preference (energy: 208, else Atwater)
NUTRIENTS = {"energy_intake": ("208", "958", "957"), "protein_intake": ("203",), "fiber_intake": ("291",),
             "sodium_intake": ("307",), "total_sugars_intake": ("269",)}
UNITS = {"energy_intake": "KCAL", "protein_intake": "G", "fiber_intake": "G", "sodium_intake": "MG",
         "total_sugars_intake": "G"}
MAX_PORTIONS = 30


class Portion(Model):
    fdc_id: int = Field(gt=0)
    grams: float = Field(gt=0, le=5000)
    as_said: str = Field(min_length=1, max_length=120)  # the user's words for the portion ("1 cup", "a palm-sized piece")


class Meal(Model):
    eaten_on: date
    what: str = Field(min_length=1, max_length=300)
    portions: list[Portion] = Field(min_length=1, max_length=MAX_PORTIONS)


def _key() -> str:
    key = keys.get("FDC_API_KEY")
    if key is None:
        errors.warn("FDC_DEMO_KEY", "FDC_API_KEY is not set: DEMO_KEY allows about 10 requests an hour")
    return key or "DEMO_KEY"


def _per_100g(nutrients: list[dict[str, Any]], number: str, value: str) -> dict[str, float]:
    """coordinate -> amount per 100 g, from the first preferred nutrient number given in the map's unit."""
    found = {str(n.get(number)): n for n in nutrients if n.get(value) is not None}
    out = {}
    for cid, numbers in NUTRIENTS.items():
        hit = next((found[x] for x in numbers if x in found and str(found[x].get("unitName", "")).upper() == UNITS[cid]),
                   None)
        if hit is not None:
            out[cid] = float(hit[value])
    return out


def food(query: str, limit: int = 8) -> dict[str, Any]:
    """`plsi meals food`: candidate foods for the user's words, each with its nutrients per 100 g."""
    if not 1 <= limit <= 25:
        raise ValidationError("--limit is 1-25", code="BAD_LIMIT")
    doc = net.get_json(f"{references.api_base(REF)}/foods/search",
                       {"query": query, "dataType": DATA_TYPES, "pageSize": limit, "api_key": _key()})
    foods = (doc or {}).get("foods") or []
    measures = _measures([f["fdcId"] for f in foods]) if foods else {}
    return {"foods": [{"fdc_id": f["fdcId"], "description": f.get("description"), "data_type": f.get("dataType"),
                       "per_100g": _per_100g(f.get("foodNutrients") or [], "nutrientNumber", "value"),
                       "measures": measures.get(f["fdcId"], [])} for f in foods],
            "source": REF}


def _measures(ids: list[int]) -> dict[int, list[dict[str, Any]]]:
    """fdc id -> the food's own household measures with their gram weights ("1 cup slices": 109 g), so a portion the
    user gives in cups or pieces becomes grams from the table, never a guess; "Quantity not specified" is left out."""
    doc = net.get_json(f"{references.api_base(REF)}/foods", {"fdcIds": ",".join(map(str, ids)), "api_key": _key()})
    out = {}
    for f in doc or []:
        rows = []
        for p in f.get("foodPortions") or []:
            said = p.get("portionDescription") or " ".join(
                x for x in (f"{p['amount']:g}" if isinstance(p.get("amount"), (int, float)) else "", p.get("modifier") or "")
                if x)
            if said and p.get("gramWeight") and "not specified" not in said.lower():
                rows.append({"measure": said, "grams": float(p["gramWeight"])})
        out[int(f["fdcId"])] = rows
    return out


def compute(file: str, out: str) -> dict[str, Any]:
    """`plsi meals compute`: the meal of `file` ({eaten_on, what, portions: [{fdc_id, grams, as_said}]}) with its
    nutrients summed from each portion's grams, written to `out` as a MealInput for `plsi meals add` (basis
    `computed`, the portions kept). A nutrient a food lacks leaves that nutrient out of the meal, never a zero."""
    meal = parse(Meal, files.load_json(file), "meal")
    ids = sorted({p.fdc_id for p in meal.portions})
    doc = net.get_json(f"{references.api_base(REF)}/foods",
                       {"fdcIds": ",".join(map(str, ids)), "format": "abridged",
                        "nutrients": ",".join(sorted({x for xs in NUTRIENTS.values() for x in xs})), "api_key": _key()})
    table = {int(f["fdcId"]): f for f in doc or []}
    if missing := [i for i in ids if i not in table]:
        raise ValidationError(f"FoodData Central has no food {', '.join(map(str, missing))}", code="FOOD_NOT_FOUND",
                              hint="plsi meals food --query '<the food>'")
    per = {i: _per_100g(table[i].get("foodNutrients") or [], "number", "amount") for i in ids}
    totals = {cid: round(sum(per[p.fdc_id][cid] * p.grams / 100 for p in meal.portions), 1) for cid in NUTRIENTS
              if all(cid in per[p.fdc_id] for p in meal.portions)}
    result = {"eaten_on": meal.eaten_on.isoformat(), "what": meal.what, "nutrients": totals, "basis": "computed",
              "portions": [{**p.dump(), "food": table[p.fdc_id].get("description")} for p in meal.portions]}
    files.atomic_write_json(Path(out), result)
    return {"meal": result, "out": out, "left_out": sorted(set(NUTRIENTS) - set(totals)), "source": REF}
