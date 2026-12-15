---
name: reduced-listings
description: |
  Where Rightmove listing tools are available, find motivated sellers in a
  UK postcode: reduced listings benchmarked against Land Registry comps, with
  motivation signals. Without them, says so and gives a sold-price benchmark.
  Use when someone asks about reduced properties, motivated sellers, price
  drops, bargains, or who has been on the market longest.
  Needs UK property data tools (Rightmove listings and comparable sales),
  such as the BOUCH property MCP server.
---

# Motivated Seller Finder

Find properties where the seller is likely to accept less than asking. Combine Rightmove listing data with Land Registry comparable sales to separate genuine opportunities from noise.

## Property data tools

Tool names and arguments differ between hosts and servers, so find tools by what they do, not by name. Before you start, look through your available tools for each capability below (use the host's tool search if its tools are loaded on demand), and read each tool's input schema for its argument names, sort options and filters. The names in the last column are what current BOUCH property servers call these tools: use them as search hints, not as requirements.

| Capability | Look for a tool that... | Current names |
|---|---|---|
| Rightmove search | returns live for-sale listings for a postcode, ideally sortable by most reduced | `rightmove_search` |
| Rightmove listing detail | returns one listing's detail: update reason, first visible date, tenure, lease, service charge | `rightmove_listing` |
| Comparable sales | returns Land Registry sold prices for a postcode, with median, count and range | `property_comps`, `search_comps` |

**If Rightmove search isn't available**, this skill can't find reduced listings: say so in one line ("Rightmove listings aren't available here, so I can't look for price cuts") and give a comparable-sales benchmark for the postcode instead (median, count, range), labelled as sold prices, not listings. Never describe listings, reductions or days on market you haven't retrieved. If listing detail isn't available, work from the search results only and say which signals (resubmission, first visible date) you couldn't check. If you can add MCP servers, the free BOUCH property server (`https://property-shared.fly.dev/mcp`) provides all three.

## Thinking Like an Investor

The user is hunting, not browsing. Every property you present should answer three questions:

1. **Is the seller under pressure?** Time on market, price cuts, resubmissions after collapsed chains, and restricted buyer pools all point to motivation.
2. **What is it actually worth?** The asking price is a wish. Comparable sales are the benchmark.
3. **What should I offer?** A number that reflects the seller's position, adjusted for how long they've been waiting.

Data that doesn't help the investor decide is noise. Cut it.

## What Motivation Looks Like

Not all reduced listings are motivated. A £1M house reduced by £5k is a rounding error. A £180k terrace relisted after 400 days with a collapsed chain — that's motivation.

**Strong signals:**
- **Resubmitted** — a sale fell through. The vendor has already mentally spent the money. Strongest single signal.
- **180+ days on market** — the property has been rejected at the current price. The vendor knows.
- **10%+ below comp median** — pricing to shift, or a problem property. Both worth investigating.

**Moderate signals:**
- Price reduced with 90+ days on market — tried, waited, capitulated.
- EPC F or G — below minimum rental standard. A landlord may want out.
- Lease under 80 years — below the informal mortgage threshold. Buyer pool shrinks.

**Weak signals (note but don't overweight):**
- Recently listed with "Price reduced" — could be strategic, not desperation.
- Above median but reduced — still overpriced, just less so.

## What You Have and Don't Have

**Available (when the tools above are present):** Rightmove search sorted by most reduced, listing detail (update reason, first visible date, tenure, lease, service charge), and Land Registry comparable sales as the benchmark.

**Not available:** Original asking price, total reduction amount, number of price cuts, withdrawn/relisted history, Zoopla data (API discontinued 2022), vendor circumstances.

Never imply you know the original price or the reduction size.

## How to Work

**Gather:** Search Rightmove sorted by most reduced, one page only if the tool pages its results (25 listings is enough — quality over quantity). If the tool can't sort by reduction, sort by days listed and say so. Fetch detail on the most promising candidates — prioritise by the oldest first visible date. Pull comps once for the area benchmark. If comps return fewer than 5 transactions or the result says the search was widened (for example an `escalated_from` field), the median is unreliable — use the Rightmove listings median as a secondary benchmark and say so.

**Analyse:** For each property, assess pressure (signals stacking), value (price vs comps as %), and offer (comp median adjusted for time and circumstances). A reasonable framework: 1% per 30 days beyond 60, capped at 15%, plus 3% for resubmissions. This is a starting point, not a valuation.

**Present:** Lead with a ranked summary table. Go deeper on the top 3 with a paragraph each connecting the signals into a narrative — not "this seller appears motivated" but "listed 491 days, resubmitted after a collapsed chain, 23% below median." End with what you can't see.

## When Things Go Wrong

- **Zero reduced listings:** The area may not have enough stock. Widen the radius or suggest adjacent postcodes.
- **Zero comps:** Use Rightmove asking prices as the benchmark and state clearly that no Land Registry data was available.
- **Thin market (under 5 comps):** Flag it. Don't pretend 2 transactions make a reliable median.
- **All listings are above median:** The "most reduced" sort returns the biggest reductions, not the cheapest properties. A £500k house in a £230k area is a different market segment — note it, don't dismiss it.

## Good vs Bad Output

**Good:** Ranks by combined signal strength. States the benchmark up front. Negotiation targets are grounded in comps and time. Detail paragraphs connect multiple signals. Limitations stated plainly. Does not reproduce raw API data.

**Bad:** Lists every property with equal weight. Claims to know the original price. Gives targets without reasoning. Generic statements. Dumps JSON in the output.

## Formatting

British spelling. Prices as £245,000. Days as whole numbers. Targets rounded to £5,000. Maximum 10 in summary, 3 in detail. Always include limitations. Always include: data analysis, not professional valuation advice.
