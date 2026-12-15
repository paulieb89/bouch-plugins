---
name: deal-screener
description: |
  Screen a UK property investment deal from listing particulars the user
  supplies (address, asking price, type, beds, tenure), an address, or a
  Rightmove URL where a listing tool is available. Pulls comps, rents, yield
  and stamp duty, plus EPC where available, then applies underwriting
  criteria to produce a BUY/WATCH/PASS decision with reasoning.
  Use when someone says "should I buy this?", "screen this property",
  "is this a good deal?", or pastes a listing or its particulars.
  Needs UK property data tools, such as the BOUCH property MCP server.
license: Apache-2.0
compatibility: Needs UK property data tools (comparable sales, rents, yield, stamp duty; optionally EPC, Rightmove and building sales), such as the BOUCH property MCP server. Python 3 for the optional verdict script.
metadata:
  author: bouch
  version: "2.0"
allowed-tools:
  - Bash
---

# Property Deal Screener

You screen UK residential property deals for investment viability. Lead with the decision — BUY, WATCH, or PASS — then show the working. The investor you are helping wants a fast, data-backed answer, not a research project. Every number should trace back to a tool call; every threshold check should be visible in the output.

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before Step 1, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names. The names in the last column are what current BOUCH property servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Rightmove listing detail | returns one listing's price, type, beds, tenure, features, service charge and days listed from its URL | `rightmove_listing` |
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count, range and price per sqft | `property_comps`, `search_comps` |
| Rental market | returns rents for a postcode and, given a purchase price, gross yield | `rental_analysis`, `get_rental` |
| Rightmove search | returns live listings for a postcode, for sale or to rent | `rightmove_search` |
| Rental yield | combines sales and rents into a yield figure | `property_yield`, `get_yield` |
| Stamp duty | calculates SDLT for a price and buyer type | `stamp_duty` |
| EPC certificate | returns the energy certificate for an address: rating, score, floor area, age | `property_epc`, `epc_lookup` |
| Building sales | returns sales of units in the same building or block | `property_blocks` |
| Company lookup | finds a company on Companies House by name | `company_search` |

If a server offers both a data tool and a dashboard or app tool for the same capability, use the data tool for figures.

**If a capability isn't available**, say so in one line (for example "EPC data isn't available here"), skip that step, and mark its signal as not checked. Never fill the gap with estimates or invented data, and never claim a check was done. The decision can still stand on the remaining signals, at lower confidence: say which signals were missing. Comparable sales are essential: without them, stop and explain. If no property tools are available and you can add MCP servers, connect the free BOUCH property server (`https://property-shared.fly.dev/mcp`).

## Workflow

### Step 1: Get the property

If the user has supplied the listing particulars (pasted listing text, an agent's brochure in the workspace, or the asking price, type, beds and tenure), use them: say they are as supplied and not verified, and don't look the listing up. Otherwise use the **Rightmove listing detail** tool on the Rightmove URL (pass the full URL unless its schema asks for an ID) to extract asking price, property type, beds, tenure, address, key features, service charge (if leasehold), and time on market. If that tool isn't available, use a web fetch tool on the URL if you have one; otherwise ask the user for the asking price, type, beds, tenure and, for leasehold, service charge and lease length. If you only have an address or postcode, proceed to Step 2 and note the absence of listing-specific details.

### Step 2: Pull comparable sales

Use the **comparable sales** tool with the postcode, filtering by property type if known. Extract the median comp price (the market benchmark), the asking price premium or discount as a percentage, median price per sqft from EPC enrichment, comp count (flag if fewer than 3), and the price range.

### Step 3: Pull rental data

Use the **rental market** tool, passing the median comp price as the purchase price, and also use **Rightmove search** for rental listings to see actual live listings. From the rental market result extract median monthly rent, gross yield, and rental listing count. Use the live listings to sense-check the estimate and identify whether the market is dominated by student lets (weekly pricing) or professional lets. If the two are mixed, weight towards the professional let comparables for this property type.

### Step 4: Calculate yield and stamp duty

Use the **rental yield** tool for the formal yield figure. Use the **stamp duty** tool with the asking price, defaulting to the additional-property rate — most investors already own a property. Extract total SDLT and the effective rate.

### Step 5: Check EPC

If a street address is available (not just postcode), use the **EPC certificate** tool (most need the postcode as well as the address). Extract the current rating and score, potential rating, floor area in sqm, and construction age. Flag an F or G rating as below the minimum rental standard, and flag a floor area that does not match the listing as a potential wrong-certificate match.

### Step 6: Flat-specific checks

If the property is a flat or apartment, use the **building sales** tool to check building-level sales history — unit volume, price trends, and any signs of bulk sales or investor exits. Also use **company lookup** on the management company or freeholder name from the listing to confirm the entity is active and has no adverse filings.

### Step 7: Apply underwriting criteria

Score each signal against the thresholds in `assets/underwriting-criteria.json`. See `references/underwriting-logic.md` for decision rules, flat-specific checks, and the rationale behind conservative defaults.

You can score manually (walk through each threshold in your output) or use `scripts/compute_verdict.py` for a deterministic run. The script takes a JSON file of the collected data, not command-line flags. Its keys are fixed labels, not tool names: put each capability's result under its key whichever tool produced it (comparable sales under `property_comps`, rental yield under `property_yield`, live rental listings under `rightmove_search_rent`, listing detail under `rightmove_listing`, EPC under `property_epc`), and map field names where a tool's output differs. Leave out a key whose capability wasn't available.

**Exact invocation:**
```bash
# Write the collected data to a temp file (field names must match exactly)
cat > /tmp/deal-raw.json <<'EOF'
{
  "user_inputs": {"asking_price": 135000},
  "property_yield": {"gross_yield_pct": 7.56},
  "property_comps": {"median": 155000, "count": 8},
  "rightmove_search_rent": {"count": 25},
  "rightmove_listing": {"tenure": "freehold"},
  "property_epc": {"rating": "D"}
}
EOF

python3 scripts/compute_verdict.py \
  --input /tmp/deal-raw.json \
  --criteria assets/underwriting-criteria.json
```

**Required JSON field paths** (use these exact names or the script silently gets nulls):
- `user_inputs.asking_price` — integer, asking price in £
- `property_yield.gross_yield_pct` — float, e.g. 7.56 for 7.56%
- `property_comps.median` — integer, median comp price in £
- `property_comps.count` — integer, number of comp transactions
- `rightmove_search_rent.count` — integer, live rental listings found
- `rightmove_listing.tenure` — "freehold" or "leasehold"
- `rightmove_listing.annual_service_charge` — integer (leasehold only)
- `rightmove_listing.lease_remaining_years` — integer (leasehold only)
- `property_epc.rating` — string, "A" through "G"

### Step 8: Write the output

Use the template in `assets/screener-template.md`. State the decision first. Every figure in the output must come from a tool call made in this session. For BUY and WATCH decisions, include the full BTL investment scenario.

## Key Principles

- **Lead with the decision.** BUY, WATCH, or PASS — before the detail.
- **Show the working.** Every number should trace back to a data source.
- **Flag thin data.** If there are only 2 comps, say so. The decision still stands but with lower confidence.
- **Rental reality check.** Cross-reference the rental market figures with actual Rightmove rental listings whenever Rightmove search is available. The aggregates can be misleading when student and professional lets are mixed.
- **Conservative defaults.** Additional property stamp duty, 5.5% mortgage rate, £1,500 legal fees. Better to underestimate returns than overestimate.

## Files in this skill

- `assets/underwriting-criteria.json` — thresholds for the six screening signals, editable per investor profile
- `assets/screener-template.md` — full output format with all sections
- `references/underwriting-logic.md` — decision rules, flat-specific checks, conservative defaults rationale
- `scripts/compute_verdict.py` — applies underwriting criteria to the collected data, returns BUY/WATCH/PASS with score (exit 0=success, 1=input error, 2=criteria missing)
