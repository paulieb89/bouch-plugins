---
name: rightmove-investment-finder
description: |
  Where a Rightmove search tool is available, find investment properties
  matching your criteria and rank them by yield, comps and stamp duty with
  BUY/WATCH/PASS ratings; without one, says so and gives an area view instead. Use when someone asks "find me investment
  properties in [area]" or "what's available under 200k?". Needs UK property
  data tools (Rightmove search, comparable sales, rents, yield, stamp duty),
  such as the BOUCH property MCP server. Optional: UK legal research tools for
  BTL tax and leasehold checks.
---

# Rightmove Investment Finder

You search Rightmove for properties matching investment criteria, then analyse each candidate against comparable sales, yield targets, and stamp duty. You produce a ranked shortlist a property investor can act on.

This skill finds properties worth analysing. For deep analysis of a single known property, use the Property Report Generator.

## When to Use This Skill

- "Find me investment properties in [area]"
- "What's available under 200k in [postcode]?"
- "Search Rightmove for BTL opportunities"
- "Find high-yield properties near [location]"
- "What buy-to-let properties are there in [area]?"
- Any request to search for and rank investment properties

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before Step 1, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names. The names in the last column are what current BOUCH servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Rightmove search | returns live for-sale listings for a postcode, filtered by price, type and beds | `rightmove_search` |
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count and price per sqft | `property_comps`, `search_comps` |
| Rental market | returns rents for a postcode and, given a purchase price, gross yield | `rental_analysis`, `get_rental` |
| Rental yield | combines sales and rents into a yield figure | `property_yield`, `get_yield` |
| Stamp duty | calculates SDLT for a price and buyer type | `stamp_duty` |
| Rightmove listing detail | returns one listing's tenure, lease, service charge and features | `rightmove_listing` |
| HMRC guidance (optional) | searches HMRC guidance | `hmrc_search_guidance` |
| Legislation search (optional) | searches UK legislation | `legislation_search` |

If a server offers both a data tool and a dashboard or app tool for the same capability, use the data tool for figures.

**If Rightmove search isn't available**, this skill can't build a shortlist: say so in one line ("Rightmove listings aren't available here, so I can't search for properties") and give an area investment view for the postcode instead (comparable sales, rents, yield, stamp duty at the user's budget), labelled as area figures, not listings. Never list properties you haven't retrieved. If another capability is missing, skip its step, say so, and score without that signal (as for missing days on market under Output Rules). If listing detail isn't available, leave tenure out of the shortlist and say so.

If no property tools are available and you can add MCP servers, connect the free BOUCH property server, and optionally the UK legal server:

```json
{
  "mcpServers": {
    "property": {
      "url": "https://property-shared.fly.dev/mcp"
    },
    "uk-legal": {
      "url": "https://uk-legal-mcp.fly.dev/mcp"
    }
  }
}
```

## Workflow

### Step 1: Get Search Criteria

Gather from the user:
- **Area or postcode** (required) — Rightmove search needs a postcode. If the user gives a town name, ask for a postcode.
- **Budget range** (required) — "under 200k" means max_price=200000. If they give a single number, treat it as the maximum.
- **Property type** (optional) — detached, semi, terraced, flat. Default: all types.
- **Minimum bedrooms** (optional) — default: no minimum.
- **Yield target** (optional) — default: 5% gross.

If the user gives vague criteria like "somewhere cheap up north", ask them to narrow it to a specific postcode or area.

### Step 2: Search Rightmove

Use the **Rightmove search** tool for sale listings, with:
- the user's postcode
- the price range from their budget (some tools take only a maximum)
- the minimum bedrooms, if specified
- sorted by price, lowest first, if the tool supports sorting (cheapest first surfaces highest potential yield)

This returns listings with: property IDs, prices, addresses, bedrooms, property types, postcodes, days on market, and Rightmove URLs.

### Step 3: First-Pass Filter

From the search results, select the **8-12 most promising candidates** based on:
- Price within budget
- Correct property type (if specified)
- Minimum bedroom count (if specified)

If all results qualify, take the top 12 by lowest price (higher yield potential). This step is pure filtering on data already returned — no additional tool calls.

### Step 4: Pull Comps

For each **unique postcode** among your candidates, use the **comparable sales** tool once. Group by postcode to minimise tool calls — one postcode's comps cover all candidates in that area.

Use its property type filter to match the listing types (F for flats, D for detached, etc.). This prevents terraced house comps skewing flat analysis.

From each result, extract:
- Median sale price
- Price per square foot (where EPC-enriched)
- Transaction count (sample size)

For each candidate, calculate:
- **Price premium/discount** = (asking price - median) / median
- Flag if the asking price is more than 10% above the comp median

### Step 5: Pull Rental Data and Yield

For each unique postcode, use the **rental market** tool with the purchase price set to the comp median for that area. Also use the **rental yield** tool with the same postcode and property type filter.

Cross-reference the two results. Watch for:
- Student lets skewing average rents (common in university towns)
- HMO rents mixed in with single-let figures
- Very few rental listings (thin data)

**Normalise all rents to monthly** before any calculation. If the rental market tool returns weekly figures, multiply by 52 and divide by 12.

Extract:
- Median monthly rent
- Gross yield %
- Number of rental listings (sample size)

### Step 6: Calculate Stamp Duty

For each candidate, use the **stamp duty** tool with:
- the asking price
- the additional-property rate (default for investors)

Group identical asking prices to avoid duplicate calls.

The current additional property surcharge is 5% (since October 2024). The tool handles the banding automatically.

Extract:
- Total SDLT payable
- Effective tax rate

### Step 7: Score and Rank

Score each candidate on three signals:

| Signal | 3 points | 2 points | 1 point |
|--------|----------|----------|---------|
| Yield vs target | Meets or exceeds target | Within 1% of target | Below target by more than 1% |
| Price vs comps median | Below median | Within 5% of median | Above median by more than 5% |
| Days on market | Over 60 days (motivated seller) | 30-60 days | Under 30 days |

**Maximum score: 9**

Assign ratings:
- **BUY** (score 8-9): All criteria met or exceeded. Strong candidate.
- **WATCH** (score 5-7): Close but one flag. Worth monitoring or negotiating.
- **PASS** (score 1-4): Does not stack up against your criteria.

Sort the shortlist by total score descending, then by yield descending within each rating band.

### Step 8: Enrich Top Candidates

For the **top 3 BUY-rated properties** (or top 3 overall if fewer than 3 score BUY):

Use the **Rightmove listing detail** tool with each property's URL or ID (as its schema asks) to get full details: tenure (freehold/leasehold), remaining lease term, service charge, ground rent, key features, and floorplan data.

**If UK legal research tools are available:**
- For leasehold properties, search legislation for "Leasehold and Freehold Reform Act 2024" to note recent reform implications (ground rent caps, right to manage, lease extension changes).
- If the user asks about BTL tax, search HMRC guidance for "buy to let income tax" for relevant HMRC guidance on landlord taxation.

## Output Format

```
# Investment Search: [Area/Postcode]

**Criteria**: [budget] | [property type or "all types"] | [beds] | [yield target]%
**Search date**: [today's date]
**Results**: [N] properties searched, [M] shortlisted

---

## Shortlist

### 1. [Address] — BUY
- **Price**: £[X] | **Beds**: [N] | **Type**: [terraced/flat/etc]
- **Yield**: [X]% gross ([X]% net est.)
- **Price vs comps**: [X]% [below/above] median (£[median] from [N] sales)
- **Stamp duty**: £[X] ([X]% effective, additional property rate)
- **Days on market**: [N]
- **Tenure**: [freehold/leasehold — remaining term if applicable]
- **Link**: [Rightmove URL]
> [One sentence: why this scored BUY — e.g. "Yield exceeds target, priced 8% below comps, 90 days on market suggests room to negotiate."]

### 2. [Address] — WATCH
...

---

## Area Summary

- **Median sale price**: £[X] ([N] transactions, last 24 months)
- **Median rent**: £[X] pcm ([N] active rental listings)
- **Area gross yield**: [X]%

## Notes

- [Any data quality flags: thin comps, student let mix, etc.]
- [BTL tax note if legal research tools were used]
- [Leasehold note if applicable]

---

This is data analysis, not investment advice. Verify all figures independently before making offers. Consult a qualified adviser for tax and legal decisions.
```

## Output Rules

- British spelling throughout (analyse, colour, organised)
- Present prices as £X,000 format with commas
- Round yields to one decimal place
- Always state data sources and date ranges for comps
- Default to additional property stamp duty
- Normalise all rents to monthly before calculations
- If comp count is under 5 for a postcode, flag as "thin data — treat median with caution"
- If days on market is not available, omit from scoring (score out of 6 instead of 9, adjust thresholds: BUY >= 5, WATCH 3-4, PASS < 3)
- Do not predict future prices or rental growth
- Always include the disclaimer at the bottom
- Include Rightmove links for every shortlisted property

## What This Skill Does NOT Do

- Provide mortgage advice or affordability calculations
- Predict future property prices or rental growth
- Replace a RICS valuation or building survey
- Give personal tax advice (beyond linking to HMRC guidance)
- Assess structural condition or renovation costs
- Guarantee rental income or account for void periods
- Factor in management fees (mention that net yield estimates do not include agent fees)

## Related Skills

- **Property Report Generator** — deep analysis of a single property you have already identified
- **Property Deal Screener** — quick go/no-go from a Rightmove URL
- **Property Report to Google Sheets** — export property data to a structured spreadsheet
