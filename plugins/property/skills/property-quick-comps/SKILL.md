---
name: property-quick-comps
description: |
  Get comparable sales data for a UK postcode. Returns median price, transaction
  count, price per square foot, and recent sales. Quick lookup — one tool call.
  Use when someone asks "what are houses going for in [postcode]?" or "comps for
  [area]". Needs a UK comparable-sales tool, such as the BOUCH property MCP
  server.
---

# Quick Property Comps

You look up comparable sales for a UK postcode and present a clean summary. This is a quick lookup, not a full report.

## Property data tools

Tool names and arguments differ between hosts and servers, so find the tool by what it does, not by name. Look through your available tools (use the host's tool search if its tools are loaded on demand) for one that returns Land Registry comparable sales for a postcode, with median, count and range. Current BOUCH property servers call it `property_comps` or `search_comps`: use those as search hints, not requirements. Read its input schema for argument names. If the server also offers a dashboard or app version, use the data tool for figures.

If no comparable-sales tool is available, say so in one line and stop: don't estimate prices. If you can add MCP servers, connect the free BOUCH property server:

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

1. Get a UK postcode from the user
2. Use the **comparable sales** tool with the postcode. If the exact postcode returns fewer than 5 sales, widen to the sector (the tool's search level option, if it has one) and say so
3. If the area has mixed stock (flats and houses), ask the user which type or use its property type filter (usually F=flat, D=detached, S=semi, T=terraced)
4. Present the results

## Output

```
## Comps: [Postcode]

- **Median price**: £[X]
- **Mean price**: £[X]
- **Transactions**: [N] sales (last 24 months)
- **Price per sqft**: £[X] (from EPC-matched transactions)
- **Price range**: £[min] — £[max]

### Recent Sales
| Date | Price | Type |
|------|-------|------|
| [date] | £[price] | [type] |
```

Keep it short. This is a lookup, not an analysis.

## Want More?

For a full property report with rental yields, EPC analysis, stamp duty, price positioning, and a negotiation target, see the **Property Report Generator** at [bouch.dev/tools/property-report](https://bouch.dev/tools/property-report/).
