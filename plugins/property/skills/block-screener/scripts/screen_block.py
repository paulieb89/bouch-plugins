#!/usr/bin/env python3
"""
Apply a block acquisition criteria profile to collected observations.

Reads observations (what the listing claims, what tools and documents show)
and a versioned criteria profile, and returns one status per criterion plus a
provisional screening disposition. It never scores, values or recommends.

Statuses:      matches provisional rule | does not match | unknown | conflict | not configured
Dispositions:  candidate for review | hold for evidence | outside working target, review exception

Exit codes:
  0 = screening produced
  1 = input error
  2 = criteria profile not found or invalid

Usage:
  python3 screen_block.py --input /tmp/block-observations.json --criteria assets/criteria-profile.example.json
"""

import argparse
import json
import sys
from pathlib import Path

MATCH = "matches provisional rule"
NO_MATCH = "does not match"
UNKNOWN = "unknown"
CONFLICT = "conflict"
NOT_CONFIGURED = "not configured"

CANDIDATE = "candidate for review"
HOLD = "hold for evidence"
EXCEPTION = "outside working target, review exception"

DEFINITE_TENURE = {"single_freehold", "multiple_titles", "leasehold"}
TENURE_VALUES = DEFINITE_TENURE | {"freehold_unspecified", "unclear"}
TOOL_STATES = {"ok", "no_records", "unavailable", "not_authorised", "not_run"}
# Order in which missing or disputed evidence changes the decision.
IMPACT_ORDER = ["tenure", "unit_count", "unit_floor_area", "price", "returns", "geography", "condition"]


EVIDENCE = {"supplied_claim", "tool", "document", "official_title", "inference"}
RECORD_EVIDENCE = {"tool", "document", "official_title"}


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def entries(obs, key, kind):
    """Validated list of evidence entries. A bare value is accepted as an unsourced supplied claim."""
    out = []
    for item in as_list(obs.get(key)):
        if not isinstance(item, dict):
            item = {"value": item, "evidence": "supplied_claim"}
        value = item.get("value")
        if kind == "int" and not (isinstance(value, int) and not isinstance(value, bool) and value >= 0):
            raise ValueError(f"observations.{key}: value must be a whole number, got {value!r}")
        if kind == "number" and not (number(value) and value >= 0):
            raise ValueError(f"observations.{key}: value must be a number, got {value!r}")
        if kind == "tenure" and value not in TENURE_VALUES:
            raise ValueError(f"observations.{key}: value must be one of {sorted(TENURE_VALUES)}, got {value!r}")
        if item.get("evidence", "supplied_claim") not in EVIDENCE:
            raise ValueError(f"observations.{key}: evidence must be one of {sorted(EVIDENCE)}, got {item.get('evidence')!r}")
        out.append({**item, "evidence": item.get("evidence", "supplied_claim")})
    return out


def single(obs, key):
    found = entries(obs, key, "number")
    if len(found) > 1:
        raise ValueError(f"observations.{key}: give one entry")
    return found[0] if found else {}


def claim_only(items):
    return bool(items) and not any(i.get("evidence") in RECORD_EVIDENCE for i in items)


def sources(items):
    seen = []
    for item in items:
        label = item.get("source")
        if label and label not in seen:
            seen.append(label)
    return seen


def evidence_types(items):
    seen = []
    for item in items:
        kind = item.get("evidence", "unstated")
        if kind not in seen:
            seen.append(kind)
    return seen


def row(criterion, status, observation, reason, items=(), **extra):
    items = list(items)
    out = {
        "criterion": criterion,
        "status": status,
        "observation": observation,
        "evidence": evidence_types(items),
        "sources": sources(items),
        "reason": reason,
    }
    out.update(extra)
    return out


def check_unit_count(obs, profile):
    rule = profile.get("unit_count") or {}
    lo, hi = rule.get("target_min"), rule.get("target_max")
    items = entries(obs, "unit_count", "int")
    if lo is None or hi is None:
        return row("unit_count", NOT_CONFIGURED, None, "No unit-count target in the criteria profile.", items)
    if not items:
        return row("unit_count", UNKNOWN, None,
                   "Number of self-contained dwellings not established. Bedrooms and buildings are not units.")
    values = sorted({i["value"] for i in items})
    if len(values) > 1:
        return row("unit_count", CONFLICT, values,
                   f"Sources give different unit counts ({', '.join(map(str, values))}). Not resolved here.", items)
    count = values[0]
    if lo <= count <= hi:
        return row("unit_count", MATCH, count, f"{count} units is inside the working target of {lo} to {hi}.", items,
                   claim_only=claim_only(items))
    blo, bhi = rule.get("broader_min"), rule.get("broader_max")
    in_broader = blo is not None and bhi is not None and blo <= count <= bhi
    reason = f"{count} units is outside the working target of {lo} to {hi}"
    if blo is not None and bhi is not None:
        reason += (f" but inside the broader range of {blo} to {bhi}."
                   if in_broader else f" and outside the broader range of {blo} to {bhi}.")
    else:
        reason += "."
    reason += " Kept for human review, not rejected."
    return row("unit_count", NO_MATCH, count, reason, items, inside_broader_range=in_broader,
               claim_only=claim_only(items))


def check_floor_area(obs, profile, unit_count):
    rule = profile.get("unit_floor_area") or {}
    minimum = rule.get("min_m2")
    items = entries(obs, "unit_floor_areas_m2", "number")
    for item in items:
        if not str(item.get("unit") or "").strip():
            raise ValueError("observations.unit_floor_areas_m2: every entry needs a 'unit' label, "
                             "such as 'Flat 1', so two sources for one flat are not counted as two flats")
    total = single(obs, "total_floor_area_m2")
    if minimum is None:
        return row("unit_floor_area", NOT_CONFIGURED, None, "No per-unit floor area rule in the criteria profile.", items)

    by_unit = {}
    for item in items:
        by_unit.setdefault(str(item["unit"]).strip(), []).append(item["value"])
    straddling = sorted(u for u, vals in by_unit.items() if min(vals) < minimum <= max(vals))
    below = sorted(u for u, vals in by_unit.items() if max(vals) < minimum)
    observation = {u: (vals[0] if len(vals) == 1 else vals) for u, vals in sorted(by_unit.items())}

    if straddling:
        return row("unit_floor_area", CONFLICT, observation,
                   f"Sources disagree on which side of {minimum} m² these units fall: {', '.join(straddling)}. Not resolved here.",
                   items)
    if below:
        detail = ", ".join(f"{u} ({' and '.join(f'{v:g}' for v in sorted(set(by_unit[u])))} m²)" for u in below)
        return row("unit_floor_area", NO_MATCH, observation,
                   f"{len(below)} of {len(by_unit)} evidenced units are below {minimum} m²: {detail}. "
                   "Kept for human review, not rejected.", items, units_below_minimum=below,
                   claim_only=claim_only(items))
    if by_unit:
        if isinstance(unit_count, int) and len(by_unit) > unit_count:
            return row("unit_floor_area", UNKNOWN, observation,
                       f"Floor areas given for {len(by_unit)} units but the unit count is {unit_count}. "
                       "Work out which is right before relying on either.", items)
        if isinstance(unit_count, int) and len(by_unit) == unit_count:
            only_claims = claim_only(items)
            basis = "is stated by the agent to be" if only_claims else "has a figure of"
            return row("unit_floor_area", MATCH, observation,
                       f"Each of the {len(by_unit)} units {basis} at least {minimum} m²."
                       + (" Claimed only: no certificate or measured survey seen." if only_claims else ""),
                       items, claim_only=only_claims)
        known = f"{len(by_unit)} of {unit_count}" if isinstance(unit_count, int) else f"{len(by_unit)} of an unknown number of"
        return row("unit_floor_area", UNKNOWN, observation,
                   f"Floor area evidenced for {known} units only. The rest are unknown.", items)
    if total:
        reason = f"Only a total of {total['value']:g} m² is given."
        if isinstance(unit_count, int) and unit_count > 0:
            reason += (f" The average of {total['value'] / unit_count:.1f} m² does not show that every unit "
                       f"is at least {minimum} m².")
        return row("unit_floor_area", UNKNOWN, {"total_m2": total["value"]}, reason, [total])
    return row("unit_floor_area", UNKNOWN, None, "No per-unit floor areas supplied or found.")


def check_tenure(obs, profile):
    rule = profile.get("tenure") or {}
    target = rule.get("target")
    items = entries(obs, "tenure", "tenure")
    if target is None:
        return row("tenure", NOT_CONFIGURED, None, "No tenure rule in the criteria profile.", items)
    if not items:
        return row("tenure", UNKNOWN, None, "Tenure and title structure not stated.")
    definite = sorted({i["value"] for i in items} & DEFINITE_TENURE)
    official_values = sorted({i["value"] for i in items if i["evidence"] == "official_title"} & DEFINITE_TENURE)
    if len(official_values) == 1:
        # The title register outranks a listing claim, so it settles a disagreement.
        definite = official_values
    if len(definite) > 1:
        return row("tenure", CONFLICT, definite,
                   "Sources disagree on tenure or title structure. Hold for official title evidence; not resolved here.",
                   items)
    if not definite:
        return row("tenure", UNKNOWN, sorted({i["value"] for i in items}),
                   "Freehold is mentioned but nothing shows one unbroken title covering every unit.", items)
    value = definite[0]
    official = any(i.get("evidence") == "official_title" for i in items if i["value"] == value)
    if value != target:
        return row("tenure", NO_MATCH, value,
                   f"Evidence points to {value.replace('_', ' ')}, not {target.replace('_', ' ')}. "
                   "Kept for human review, not rejected.", items, verified=official)
    if official:
        return row("tenure", MATCH, value, "Official title evidence supplied for one freehold title.", items, verified=True)
    return row("tenure", MATCH, value,
               "Claimed only. A listing claim is not proof of title, or of the ability to split or refinance.",
               items, verified=False)


def check_price(obs, profile):
    rule = profile.get("price") or {}
    lo, hi = rule.get("min_gbp"), rule.get("max_gbp")
    price = single(obs, "asking_price")
    items = [price] if price else []
    if lo is None and hi is None:
        return row("price", NOT_CONFIGURED, price.get("value"),
                   "No budget or price range in the criteria profile. No affordability view is given.", items)
    if not price:
        return row("price", UNKNOWN, None, "Asking or guide price not stated.")
    value = price["value"]
    if (lo is not None and value < lo) or (hi is not None and value > hi):
        return row("price", NO_MATCH, value, "Outside the configured price range. Kept for human review.", items)
    return row("price", MATCH, value, "Inside the configured price range.", items)


def check_returns(obs, profile):
    rule = profile.get("returns") or {}
    hurdle = rule.get("min_gross_yield_pct")
    price = single(obs, "asking_price").get("value")
    rent = single(obs, "annual_rent")
    gross = None
    if number(price) and price > 0 and rent:
        gross = round(rent["value"] / price * 100, 2)
    items = [rent] if rent else []
    if hurdle is None:
        return row("returns", NOT_CONFIGURED, None,
                   "No return hurdle in the criteria profile. No yield threshold or viability claim is made.",
                   items, gross_yield_pct_on_supplied_inputs=gross)
    if gross is None:
        return row("returns", UNKNOWN, None, "Rent or price missing, so gross yield cannot be worked out.", items)
    status = MATCH if gross >= hurdle else NO_MATCH
    return row("returns", status, gross,
               f"Gross yield on the supplied rent and price is {gross}% against a hurdle of {hurdle}%. "
               "Supplied figures, before costs.", items, gross_yield_pct_on_supplied_inputs=gross)


def check_geography(obs, profile):
    rule = profile.get("geography") or {}
    allowed = rule.get("postcode_areas")
    postcode = ((obs.get("location") or {}).get("postcode") or "").upper().replace(" ", "")
    if not allowed:
        return row("geography", NOT_CONFIGURED, postcode or None, "No target area in the criteria profile.")
    if not postcode:
        return row("geography", UNKNOWN, None, "Postcode not stated.")
    hit = any(postcode.startswith(a.upper().replace(" ", "")) for a in allowed)
    return row("geography", MATCH if hit else NO_MATCH, postcode,
               "Inside the configured target area." if hit else "Outside the configured target area. Kept for human review.")


def check_condition(obs, profile):
    rule = profile.get("condition") or {}
    if not rule.get("notes"):
        return row("condition", NOT_CONFIGURED, None, "No condition rule in the criteria profile.")
    return row("condition", UNKNOWN, (obs.get("condition") or {}).get("value"),
               "Condition needs a human view against: " + rule["notes"])


def screen(data, profile):
    obs = data.get("observations") or {}
    unit_row = check_unit_count(obs, profile)
    count = unit_row["observation"] if isinstance(unit_row["observation"], int) else None
    rows = [unit_row, check_floor_area(obs, profile, count), check_tenure(obs, profile), check_price(obs, profile),
            check_returns(obs, profile), check_geography(obs, profile), check_condition(obs, profile)]
    status = {r["criterion"]: r["status"] for r in rows}

    exceptions = [r["criterion"] for r in rows if r["status"] == NO_MATCH]
    blockers = [c for c in ("unit_count", "unit_floor_area", "tenure") if status[c] in (UNKNOWN, CONFLICT)]
    blockers += [r["criterion"] for r in rows if r["status"] == CONFLICT and r["criterion"] not in blockers]
    if exceptions:
        disposition, why = EXCEPTION, "Does not match the provisional rule for: " + ", ".join(exceptions) + "."
    elif blockers:
        disposition, why = HOLD, "Evidence missing or disputed for: " + ", ".join(blockers) + "."
    else:
        disposition, why = CANDIDATE, "Nothing found against the provisional rules."

    outstanding = []
    for criterion in IMPACT_ORDER:
        r = next(x for x in rows if x["criterion"] == criterion)
        if r["status"] == CONFLICT:
            need = ("Official title register and plan for every unit and building, to settle the conflict."
                    if criterion == "tenure" else "Resolve the conflict with a primary source.")
            outstanding.append({"criterion": criterion, "need": need, "rank": 0})
        elif r["status"] == UNKNOWN:
            outstanding.append({"criterion": criterion, "need": r["reason"], "rank": 1})
        elif criterion == "tenure" and r["status"] == MATCH and not r.get("verified"):
            outstanding.append({"criterion": criterion,
                                "need": "Official title register and plan for every unit and building.", "rank": 2})
        elif criterion == "unit_floor_area" and r.get("claim_only"):
            outstanding.append({"criterion": criterion,
                                "need": "EPC certificate or measured area for each unit.", "rank": 2})
        elif criterion == "unit_count" and r.get("claim_only"):
            outstanding.append({"criterion": criterion,
                                "need": "Confirm the number of self-contained units from a record or an inspection.",
                                "rank": 3})
    outstanding.sort(key=lambda o: o.pop("rank"))

    tools = {}
    for name, state in (data.get("tools") or {}).items():
        state = state if isinstance(state, dict) else {"status": state}
        code = state.get("status")
        if code not in TOOL_STATES:
            raise ValueError(f"tools.{name}.status must be one of {sorted(TOOL_STATES)}")
        tools[name] = {"status": code, "note": state.get("note")}
    unavailable = sorted(n for n, s in tools.items() if s["status"] in ("unavailable", "not_authorised"))
    not_run = sorted(n for n, s in tools.items() if s["status"] == "not_run")
    on_claims = [r["criterion"] for r in rows[:3]
                 if r.get("claim_only") or (r["criterion"] == "tenure" and r["status"] == MATCH and not r.get("verified"))]

    notes = []
    category = obs.get("listing_category")
    if category and str(category).lower() not in ("residential", "flats", "block of flats"):
        notes.append(f"Listed as '{category}'. Listing category is never a reason to reject.")
    if unavailable:
        notes.append("Not checked because the tool was unavailable: " + ", ".join(unavailable)
                     + ". Unavailable is not the same as no record found.")
    if not_run:
        notes.append("Available but not run: " + ", ".join(not_run) + ". Nothing was checked against those records.")
    if on_claims:
        notes.append("Rests on the agent's claims only, with no record seen: " + ", ".join(on_claims) + ".")
        if disposition == CANDIDATE:
            why = "Nothing found against the provisional rules, on the agent's claims alone for: " + ", ".join(on_claims) + "."
    not_configured = [r["criterion"] for r in rows if r["status"] == NOT_CONFIGURED]
    if not_configured:
        notes.append("Not configured in this profile: " + ", ".join(not_configured) + ".")

    return {
        "subject": data.get("subject") or {},
        "screened_on": data.get("screened_on"),
        "criteria_version": profile.get("version"),
        "criteria_status": profile.get("status"),
        "disposition": disposition,
        "disposition_reason": why,
        "rests_on_claims_only": on_claims,
        "criteria": rows,
        "outstanding_evidence": outstanding,
        "tool_coverage": tools,
        "notes": notes,
        "boundary": "Provisional screen only. No score, valuation, title opinion or purchase recommendation.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True)
    parser.add_argument("--criteria", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        profile = json.loads(Path(args.criteria).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"criteria profile: {err}", file=sys.stderr)
        return 2
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        result = screen(data, profile)
    except (OSError, ValueError, AttributeError, TypeError) as err:
        print(f"input: {err}", file=sys.stderr)
        return 1
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
