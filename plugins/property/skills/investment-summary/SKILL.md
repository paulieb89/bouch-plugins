---
name: investment-summary
description: |
  Generate a property investment summary from listing particulars the user
  supplies, or from a Rightmove URL where a listing tool or web access is
  available. Combines the listing details with area comparables, the rental
  market and key financials in a structured investment brief. Use when
  someone shares a listing or its particulars and wants to know if it's worth
  buying, what the yield would be, or how it compares to the area. Needs UK property data tools, such as the
  BOUCH property MCP server.
---

# Investment Summary Generator

You take a property listing (particulars the user supplies, or a Rightmove URL) and produce a structured investment summary that a property investor, landlord, or developer can use to make a decision.

## When to Use This Skill

- Someone shares listing particulars or a Rightmove URL
- "Is this property worth buying?"
- "What's the yield on this?"
- "Pull me an investment summary"
- "How does this compare to the area?"
- "Should I make an offer?"

## Required Setup

This skill needs UK property data tools and, if no listing-detail tool is available, web access to fetch the Rightmove listing page.

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before Step 1, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names. The names in the last column are what current BOUCH property servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Rightmove listing detail | returns one listing's details from its URL | `rightmove_listing` |
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count and range | `property_comps`, `search_comps` |
| EPC certificate | returns the energy certificate for an address: rating, floor area | `property_epc`, `epc_lookup` |
| Rental market | returns rents for a postcode and, given a purchase price, gross yield | `rental_analysis`, `get_rental` |
| Rightmove search | returns live listings for a postcode, for sale or to rent | `rightmove_search` |
| Rental yield | combines sales and rents into a yield figure | `property_yield`, `get_yield` |
| Stamp duty | calculates SDLT for a price and buyer type | `stamp_duty` |

If a server offers both a data tool and a dashboard or app tool for the same capability, use the data tool for figures.

**If a capability isn't available**, say so in one line (for example "Rightmove rental listings aren't available here"), skip that call, and leave the matching part of the summary as "not available" rather than estimating it. Comparable sales are essential: without them, stop and explain. If no property tools are available and you can add MCP servers, connect the free BOUCH property server (`https://property-shared.fly.dev/mcp`).

## Workflow

### Step 1: Get the Listing Details

If the user has supplied the listing particulars (pasted listing text, an agent's brochure in the workspace, or the key facts), use them: say they are as supplied and not verified, and skip the lookups below. Otherwise try the **Rightmove listing detail** tool with the full URL first. If it isn't available or errors (some property IDs, especially newer or commercial listings, can fail), fall back to a web fetch tool on the same URL. If neither works, ask the user for the listing details.

Extract: address, postcode, asking price, property type, bedrooms/size, tenure, EPC, key features, service charge/ground rent, council tax band.

**Important:** Rightmove listings often hide the exact house number. Ask the user to confirm the full address (including house number) before pulling EPC or area data in Step 2. Getting the address wrong means the comps and EPC will be off.

### Step 2: Pull Area Data

**Call sequence matters. Pull data in this order:**

1. **Comparable sales** for the postcode (and address, if the tool takes one): the last 24 months, the property type to match the listing (usually F/D/S/T), and the narrowest area the tool offers that still returns 5 or more sales. Extract the **median price** for yield calculations.
2. **EPC certificate** for the specific address. Flag if floor area mismatches the listing.
3. **Rental market** for the postcode, with the purchase price set to the median comp price from step 1, so it returns a gross yield.
4. **Rightmove search** for rental listings, to see actual rents. This matters because rental market aggregates can mix weekly student lets with monthly professional lets, producing misleading medians.
5. **Rental yield** for the postcode, as a second yield calculation to cross-check.
6. **Stamp duty** for the asking price.
7. **Rightmove search** for sale listings, for current sales market context.

### Step 3: Normalise Rental Data

**Critical:** Before calculating any yields, normalise all rents to monthly. Weekly prices (common in student areas like Nottingham) must be converted: weekly x 52 / 12 = monthly.

Segment the rental market:
- **Professional lets:** monthly pricing, standard tenancies. Use these for BTL yield calculations.
- **Student lets:** weekly pricing, HMO-style. Report separately. Only use for yield if the user asks about student HMO.

If the rental market aggregates look wrong (e.g. median rent is suspiciously low), check the raw Rightmove rental listings to see if student lets are skewing the data.

### Step 4: Calculate Financials

**For residential buy-to-let:**
- Gross yield = (annual professional rent / purchase price) x 100
- Use the **professional let median** from the normalised Rightmove rental listings, NOT the mixed rental market aggregate. If Rightmove search isn't available, use the rental market figure and say it may mix student and professional lets
- Compare with the rental yield tool's output. If they differ, explain why.
- Net yield estimate: deduct 30% for management, voids, maintenance, insurance
- Stamp duty from the stamp duty tool (calculate both primary and additional property scenarios)
- Total acquisition cost = price + SDLT + estimated £2,000 legal/survey fees

**For commercial:**
- Gross yield from estimated commercial rent (note: the property tools' rental data is residential only)
- Note business rates liability
- Flag different lending requirements

### Step 4: Write the Summary

Structure the output as:

```
## Investment Summary: [Address]

**Asking Price:** £X | **Tenure:** X | **EPC:** X | **Type:** X

### Property
[2-3 sentences: what it is, size, key features, condition notes]

### Area Comparables ([postcode sector], last 24 months)
- Transaction count, median, mean, range
- Where the asking price sits relative to median (above/below, by how much %)

### Current Sales Market ([radius])
- Properties listed, median asking, range
- How this property compares to what else is available

### Rental Market ([radius])
- Listings, median rent, range
- Flag if data is residential but property is commercial

### Yield Estimate
- Gross yield %
- Net yield estimate %
- Stamp duty amount
- Total acquisition cost

### Key Considerations
- 3-5 bullet points: risks, opportunities, things to investigate
- Be specific: "vacant for X months suggests negotiation room" not "consider market conditions"

### Summary
- One paragraph: is this fairly priced, what's the investment case, what would you want to check before making an offer
```

## Output Rules

- British spelling throughout
- Present prices as £X,000 format
- Round yields to one decimal place
- Always state data sources and date ranges
- If data is thin (fewer than 5 comps), flag it explicitly
- Do not predict future prices
- Do not give mortgage or tax advice
- Flag if residential rental data is being used for a commercial property
- Note the disclaimer: data analysis, not professional valuation

## What This Skill Does NOT Do

- Provide mortgage affordability calculations
- Give tax advice (beyond basic SDLT)
- Predict price movements
- Replace a RICS survey or valuation
- Assess structural condition
- Advise on planning permission or listed building consent
