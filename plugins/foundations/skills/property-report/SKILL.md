---
name: property-report
description: |
  UK property analysis: comparable sales, EPC ratings, rental yields,
  stamp duty, market context, and a BUY/WATCH/PASS verdict for a named
  address or postcode. Use to analyse a property, value a house, check
  what a place is worth, compare area prices, assess rental yield, or
  pull a full investment report. British spelling, UK stamp duty bands,
  Land Registry sales and rental data via UK property data tools such as
  the BOUCH property MCP, plus EPC and Rightmove where the host provides them.
license: Apache-2.0
compatibility: Needs UK property data tools (comparable sales, rents, yield, stamp duty; optionally EPC, Rightmove and building sales), such as the BOUCH property MCP server, and Python 3 for post-processing scripts.
metadata:
  author: bouch
  version: "2.0"
allowed-tools:
  - Bash
  - Read
  - Write
---

# Property Report Generator

Analyse a UK residential property or area and produce a grounded investment report: comps, EPC, rental, yield, stamp duty, market context, and a BUY/WATCH/PASS verdict.

You compose real data (Land Registry, EPC register, Rightmove) from the property data tools the host provides, then hand the aggregated data to deterministic Python scripts for normalisation, yield maths, underwriting, and rendering. This keeps the numbers right and the output consistent.

## When to use

- "What's this property worth?" / "Analyse 14 Elm Street, NG1 5BT"
- "Are these comps for SW2 reasonable?"
- "Is this a good rental investment?"
- "Pull me a property report" / "Give me a property snapshot"
- Any request involving UK property valuation, comparison, or investment analysis

Do NOT use this skill for:
- Mortgage advice or affordability calculations
- Structural / surveyor work
- Legal advice on purchase
- Predicting future prices

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before the workflow, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names. The names in the last column are what current BOUCH property servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count, range and price per sqft | `property_comps`, `search_comps` |
| EPC certificate | returns the energy certificate for an address: ratings, floor area, annual costs | `property_epc`, `epc_lookup` |
| Rental market | returns rents for a postcode and, given a purchase price, gross yield | `rental_analysis`, `get_rental` |
| Rightmove search | returns live listings for a postcode, for sale or to rent | `rightmove_search` |
| Rental yield | combines sales and rents into a yield figure | `property_yield`, `get_yield` |
| Stamp duty | calculates SDLT for a price and buyer type | `stamp_duty` |
| Rightmove listing detail (optional) | returns one listing's details from its URL | `rightmove_listing` |
| Building sales (optional) | returns sales of units in the same building or block | `property_blocks` |
| Company lookup (optional) | finds a company on Companies House by name | `company_search` |
| Planning (optional) | returns planning applications near a postcode | `planning_search` |

If a server offers both a data tool and a dashboard or app tool for the same capability, use the data tool for figures.

**If a capability isn't available**, say so in one line (for example "EPC data isn't available here"), skip that call, and show the matching part of the report as "not available" rather than estimating it. Never claim a check was done. Comparable sales are essential (see Preflight).

## Setup — connect the MCP once

If the host already provides property data tools (for example BOUCH, where the property pack connects them), skip this. Otherwise this skill depends on a UK property MCP server being connected. Two options, depending on how the user installed this skill.

**Option 1 — Plugin (recommended, bundles the MCP):**

```
/plugin marketplace add paulieb89/bouch-plugins
/plugin install foundations@bouch-plugins
```

Installs this skill plus nine others and pre-wires the Ledgerhall MCP gateway (`uk-business-mcp.fly.dev`), which fronts property, legal, and due-diligence data.

**Option 2 — MCP direct (standalone install):**

If the user installed this skill via `npx skills add paulieb89/bouch-mcp-skills` or git clone, they need to add the MCP manually:

```
claude mcp add --transport http property https://property-shared.fly.dev/mcp
```

For claude.ai and Claude Desktop, paste the same URL under Settings → MCP Servers. No API key. Free, hosted.

## Preflight — verify the MCP is live

Before running the workflow, find the **comparable sales** tool (see Property data tools). If you can't find one, or a call to it with the user's postcode returns a tool-not-found or connection error:

1. Stop. Don't try to improvise.
2. Tell the user the property MCP isn't connected.
3. Show them Option 1 or Option 2 above depending on whether they're on Claude Code with plugin support.
4. Ask them to reconnect and retry.

If it returns data (even empty results), proceed to the lane-selection step.

## Pick a lane first

Before calling any tool, decide which lane the query fits. Don't chain every tool by default.

**Lane A — Specific property** ("what's 14 Elm St worth?", any named street address)
- Capabilities: comparable sales → EPC certificate → rental market → Rightmove search → rental yield → stamp duty
- Output: full report rendered from `assets/report-template.md`

**Lane B — Area investment scan** ("should I buy in NG11 9HD?", postcode-only investment queries)
- Capabilities: comparable sales (no address — EPC-enriched where the tool offers it) → rental market → rental yield
- Skip: EPC certificate (comps may already carry it), stamp duty unless the user gives a budget
- Output: area overview in prose, not the full template

**Lane C — Quick stat** ("typical prices in NG11 9HD?", one-shot questions)
- Capabilities: comparable sales only
- Output: 2-3 sentence answer with inline stats. No template, no verdict.

Default to Lane B for vague postcode queries. Lane A needs a street address.

### Known behaviours of the BOUCH property servers

These notes name the BOUCH property servers' tools. Apply each one to whichever tool fills that capability on your host, and check the tool's schema: not every server has every argument.

- **Do NOT use an aggregate report tool (such as `property_report`) for investment analysis** — it's a convenience tool that blends all stock types, returns a sector-wide median regardless of `property_type`, and rejects postcode-only input. The blended median distorts every downstream calculation (yield, premium, comp discount). Always use the individual comparable sales, rental yield and rental market tools so you can filter by `property_type` and narrow `search_level`. Only use an aggregate report for a quick area overview where like-for-like comparison isn't needed.
- **Comparable sales tools usually support three `search_level` values — use the narrowest that returns ≥5 comps:**
  - `"postcode"` — exact postcode match only (e.g. NG7 1DB), tightest like-for-like, often 2–8 results
  - `"sector"` (default) — full sector (e.g. NG7 1), 20–50 results, risks blending distinct sub-areas (Radford vs University Park)
  - `"district"` — full district (e.g. NG7), broad, only use as fallback when sector is thin
  - Start at `"postcode"`, widen only if `count < 5`. If you widen, flag it in the output ("sector median used because postcode-only returned 3 comps").
- **Always pass the property type to comparable sales and rental yield when you know it** (F=flat, D=detached, S=semi, T=terraced). Without the filter, a terrace investment gets benchmarked against detached housing in the same postcode. The premium/discount figure becomes meaningless.
- **Argument names differ between servers.** Read each tool's input schema before calling it: strict validation rejects a wrong argument name with "missing required argument" or similar. For example, company lookup takes `name` on one BOUCH server and `query` on the other, and price paid records take a `limit`, not a date range. On the property-shared server, Rightmove listing detail wants the **full Rightmove URL string** as `property_id`, not the bare number.
- **Rental yield with a property type filter can return null rent** if there are too few type-matched rental listings. If the filtered call returns `"median_monthly_rent": null`, retry without the type filter and use the blended sector result, noting the fallback in the output.
- **EPC certificate tools require `postcode`** — `address` is optional and refines the match. Calling with `address` only (e.g. `address="39 Havenwood Rise, NG11 9HD"`) throws a `missing_argument` validation error. Always pass both: `postcode="NG11 9HD", address="39 Havenwood Rise"`. If the returned certificate's floor area or property type doesn't match the listing, flag as a potential wrong-certificate match — do not treat a mismatched EPC as ground truth.
- **Rightmove rent search radius** — the default radius is narrow (often 0.25mi). For rental searches in suburban / low-density postcodes this routinely returns 0 listings. Start rent queries at `radius=1` (one mile) and narrow only if flooded. Sale queries can stay at default — for-sale stock is denser.
- **Blended comparable sales** — a sector-level median without a `property_type` filter blends all stock (flats, semis, detacheds). When the listing is a specific type, always filter (`property_type=T` for terraced, etc.) so the premium/discount calculation is like-for-like. Call out the blended baseline if you could not filter.

## Workflow (Lane A — the full report)

### Step 1 — Gather

Call the MCP tools in this order, in parallel where dependencies allow:

1. **Comparable sales** with the postcode + property type filter + `search_level="postcode"` (tightest). If `count < 5`, retry with `search_level="sector"`; flag the widening in the output. Do NOT skip the type filter when you know the type. Extract median price — this feeds later steps.
2. **EPC certificate** with the postcode (required) + address (optional, refines the match): `postcode="NG11 9HD", address="39 Havenwood Rise"`. Returns current + potential rating, floor area, annual costs.
3. **Rental market** with the postcode AND the purchase price set to the median from Step 1, to populate gross yield.
4. **Rightmove search** for rental listings with `radius=1` for actual listings (rental market aggregates can be misleading — see `references/rental-normalisation.md`). Default radius is ~0.25mi which often returns zero in low-density postcodes — start at 1 mile and narrow only if results flood.
5. **Rental yield** with the postcode (same property type filter as Step 1 if used).
6. **Stamp duty** with the median price. If primary residence not specified, compute both (additional_property=true and =false).
7. **Rightmove search** for sale listings, for current-market context.

Collect all responses into a single JSON object and save it to `/tmp/property-report-raw.json`. The scripts read fixed keys, which are labels rather than tool names: put each capability's result under its key whichever tool produced it — comparable sales under `property_comps`, EPC under `property_epc`, rental market under `rental_analysis`, Rightmove rental listings under `rightmove_search_rent` (sale listings under `rightmove_search`), rental yield under `property_yield`, stamp duty under `stamp_duty` — and map field names where a tool's output differs. Leave out a key whose capability wasn't available.

### Step 2 — Normalise

Run the rental normaliser:

```bash
python scripts/normalise_rents.py --input /tmp/property-report-raw.json --output /tmp/property-report-rental.json
```

This converts weekly rents to monthly, separates student from professional lets, and flags if the market is dominated by one segment. Read `references/rental-normalisation.md` if you need to understand why this matters.

### Step 3 — Yield

```bash
python scripts/compute_yield.py --input /tmp/property-report-raw.json --rental /tmp/property-report-rental.json --output /tmp/property-report-yield.json
```

Returns gross yield, net yield (after 30% cost allowance), and comparison against the rental yield tool's own output. If they diverge materially, both are reported.

### Step 4 — Underwrite

```bash
python scripts/underwrite.py --input /tmp/property-report-raw.json --yield /tmp/property-report-yield.json --criteria assets/underwriting-defaults.json --output /tmp/property-report-verdict.json
```

Returns `{decision: BUY|WATCH|PASS, score, reasons[]}`. The defaults in `assets/underwriting-defaults.json` are for a standard UK BTL investor. To apply a client's own criteria, copy the JSON, edit thresholds, and pass it via `--criteria`.

### Step 5 — Render

```bash
python scripts/render_report.py --raw /tmp/property-report-raw.json --rental /tmp/property-report-rental.json --yield /tmp/property-report-yield.json --verdict /tmp/property-report-verdict.json --template assets/report-template.md --output /tmp/property-report.md
```

Read the resulting markdown, sanity-check for obvious data issues (see Step 6), then present it to the user.

### Step 6 — Sanity check

Before presenting, spot-check:
- EPC floor area vs listing size (if mismatched, flag — see `references/epc-nuance.md`)
- Comp transaction count (<5 = thin market, say so)
- Rental sample — if student lets dominate, say professional-let yield may not apply
- Stamp duty — is the user a first-time buyer, primary-residence buyer, or additional-property buyer? If unspecified, show both.

### Step 7 — Present + offer save

Present the rendered report. End with:

> Want me to save this to a Google Sheet or draft an email with the summary?

If yes, use the Strata server actions (sheets + gmail) to persist. Do not save without asking.

## Workflow (Lane B — area scan)

Skip the EPC certificate, stamp duty, and the full render. Do Steps 1 (subset), 2, 3. Present as prose, emphasise yield and market context. Offer Step 7 only if the user seems serious about the area.

## Workflow (Lane C — quick stat)

One MCP call, one inline answer. Example: "Median sale price in NG11 9HD over the last 24 months is £182k across 38 transactions. Mostly 3-bed semis (EPC D typical)."

## Flat-specific extras (optional)

For leasehold flats, three extra capabilities are useful when available:
- **Building sales** — other units trading in the same building
- **Company lookup** — freeholder / management company on Companies House
- **Planning** — nearby development affecting value or views

Only call these if the property is a flat AND the context warrants it.

## Output rules

- British spelling (analyse, colour, organised)
- £245,000 not 245000; round yields to 1dp
- Always state data source + date range for comps
- If data is missing, say so — do not guess
- Do not speculate on future prices
- Always include the disclaimer: data analysis, not professional valuation advice

## Files in this skill

- `scripts/normalise_rents.py` — weekly→monthly, student/pro separation
- `scripts/compute_yield.py` — gross/net yield with explicit assumptions
- `scripts/underwrite.py` — BUY/WATCH/PASS against criteria JSON
- `scripts/render_report.py` — fills the template with all gathered data
- `references/epc-nuance.md` — EPC grades, MEES, retrofit context
- `references/stamp-duty-2026.md` — current SDLT bands, surcharges, FTB relief
- `references/yield-benchmarks.md` — what counts as a good yield by UK region
- `references/rental-normalisation.md` — why rental market aggregates can mislead
- `assets/report-template.md` — the BOUCH-voice report shell
- `assets/underwriting-defaults.json` — default thresholds (editable per client)

## What this skill does NOT do

- Mortgage advice or affordability
- RICS-grade valuation
- Legal conveyancing advice
- Structural condition
- Future price prediction

Always include: *this is data analysis, not professional valuation advice*.
