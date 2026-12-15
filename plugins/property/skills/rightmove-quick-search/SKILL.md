---
name: rightmove-quick-search
description: |
  Where a Rightmove search tool is available, list what is on the market
  and compare asking prices against recent sales; without one, says so and
  gives a sold-price snapshot instead. Use
  when someone asks "what's on Rightmove in [area]?" or "show me properties
  under [price]". Needs UK property data tools (Rightmove listings and
  comparable sales), such as the BOUCH property MCP server.
---

# Quick Rightmove Search

You search Rightmove for current listings, then pull comparable sales for the same area so the user can see how asking prices compare to what properties actually sold for. This turns a raw property search into something useful.

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before you start, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names. The names in the last column are what current BOUCH property servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Rightmove search | returns live for-sale listings for a postcode, with price, beds, type and days listed | `rightmove_search` |
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count and range | `property_comps`, `search_comps` |

If a server offers both a data tool and a dashboard or app tool for the same capability, use the data tool for figures.

**If Rightmove search isn't available**, say so in one line ("Rightmove listings aren't available here"), then give a comparable-sales snapshot for the postcode instead (median, count, range, recent sales; widen to the postcode sector if the exact postcode has fewer than 5 sales, and say so), labelled as sold prices, not listings. Don't describe listings you haven't retrieved. If comparable sales aren't available, show the listings without the **vs Comps** column and say why.

If no property tools are available at all and you can add MCP servers, connect the free BOUCH property server:

```json
{
  "mcpServers": {
    "property": {
      "url": "https://property-shared.fly.dev/mcp"
    }
  }
}
```

## Workflow

1. Get a UK postcode and optional filters: budget range, property type (detached, semi, terraced, flat), minimum bedrooms.

2. Use the **Rightmove search** tool with the postcode, price range and filters, for sale listings. Sort by price, lowest first, if the tool supports sorting.

3. Use the **comparable sales** tool for the same postcode. If the user specified a property type, use its property type filter (usually F/D/S/T) to get relevant comps. This gives you the median sale price, price range, and recent transactions.

4. Now you have two datasets: what is being asked and what actually sold. Compare them:
   - Is the median asking price above or below the median sale price?
   - Which listings are priced below the comp median (potential value)?
   - Which are priced well above (overpriced or aspirational)?
   - What is the price spread like — tight market or wide range?

5. Present a market snapshot with the comparison, then list the 15 most noteworthy properties. Prioritise those priced below the comp median, recently reduced, or longest on market. Include the comp comparison for each.

## Output

```
## Rightmove: [Postcode]

### Market Context

- **On the market**: [N] properties ([type breakdown])
- **Median asking price**: £[X]
- **Median sale price** (last 24 months): £[X] from [N] transactions
- **Asking vs sold**: Asking prices are [X]% [above/below] recent sales
- **Price reductions**: [N] properties reduced (biggest cut: £[X] off)

### What This Tells You

[2-3 sentences interpreting the gap. E.g. "Asking prices are running 8% above what properties have actually sold for in this postcode over the last two years. The [N] reduced properties suggest some sellers are coming back to reality. Properties priced at or below £[comp median] are closer to where the market has actually transacted."]

---

### Listings (15 of [N])

| # | Address | Asking | Beds | Type | vs Comps | Days | Note |
|---|---------|--------|------|------|----------|------|------|
| 1 | [addr] | £[X] | [N] | [type] | -8% below | [N] | Below median |
| 2 | [addr] | £[X] | [N] | [type] | +12% above | [N] | Reduced £15k |
| 3 | [addr] | £[X] | [N] | [type] | -3% below | 90 | Long listed |
| ... | | | | | | | |

**vs Comps** = how the asking price compares to the median sale price for this postcode and property type. Negative means below what properties have sold for. Positive means above.

[N] more properties matched your filters.
```

## Output Rules

- British spelling throughout
- Prices as £X,000 with commas
- The **vs Comps** column is the key insight — always calculate it
- If comp data is thin (under 5 transactions), flag it: "Comp median based on only [N] sales — treat with caution"
- Do not estimate rental yields, calculate stamp duty, or give investment ratings
- Do not predict price movements
- Do not list more than 15 properties

## Want More?

This tells you what is on the market and whether asking prices look fair. It does not tell you which properties are worth buying as investments.

For yield calculations, stamp duty, investment scoring, and BUY/WATCH/PASS ratings, see the **Rightmove Investment Finder** at [bouch.dev/tools/rightmove-investment-finder](https://bouch.dev/tools/rightmove-investment-finder/).

For deep analysis of a single property, see the **Property Report Generator** at [bouch.dev/tools/property-report](https://bouch.dev/tools/property-report/).
