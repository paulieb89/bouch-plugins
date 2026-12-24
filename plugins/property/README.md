# BOUCH Property Plugin

8 Claude skills for UK property investors. Land Registry sales data, EPC certificates and stamp duty from a single MCP connection, with rental, yield and listing analysis from particulars you supply or an authorised data source.

> **Current data boundary (December 2026).** The free hosted property server no longer serves listing, rental or yield tools, because they relied on portal data BOUCH is not licensed to reuse. Those tools return an authentication error. Skills that need them say so and work from what you supply instead. Restoring authorised current-market listing data is planned and tracked in [property-shared#103](https://github.com/paulieb89/property-shared/issues/103).

**Install:**

```
/plugin marketplace add paulieb89/bouch-plugins
/plugin install property@bouch-plugins
/reload-plugins
```

Skills are available as `/property:property-report`, `/property:deal-screener`, etc.

---

## What's included

| Skill | What it does |
|-------|-------------|
| `property-report` | Full investment report from an address or postcode: comps, EPC, stamp duty and a BUY/WATCH/PASS verdict; yield and rental analysis need a supplied rent or an authorised source |
| `deal-screener` | Fast BUY/WATCH/PASS screen against underwriting criteria from supplied listing particulars or an address |
| `block-screener` | Screen a block of flats sold as one lot against your acquisition criteria (units, floor area of each unit, single freehold): per-criterion status with sources and what to check next. No score or recommendation |
| `investment-summary` | Client-ready investment brief from supplied listing particulars |
| `rightmove-investment-finder` | Rank listings by yield. Needs an authorised listing source; unavailable on the free hosted server |
| `rightmove-quick-search` | Compare asking prices with recent sales. Needs an authorised listing source; unavailable on the free hosted server |
| `property-quick-comps` | Median price, transaction count, price per sqft for a postcode |
| `reduced-listings` | Find motivated sellers from price cuts and time on market. Needs an authorised listing source; unavailable on the free hosted server |

## MCP server

This plugin connects to `property-shared.fly.dev`, a free hosted MCP server providing:

- **Land Registry** — comparable sales with EPC enrichment (price per sqft)
- **EPC register** — energy certificates, floor area, current and potential ratings
- **SDLT calculator** — stamp duty for any purchase price and buyer type

Listing, rental and yield tools are listed by the server but disabled; see the data boundary note above.

No API key required. Free.

The skills find tools by what they do (comparable sales, EPC certificate, Rightmove search and so on), not by tool name, so they also work where a host provides property tools under other names, as BOUCH does. If a capability isn't available on the host, the skill says so and carries on without it, rather than estimating.

## Data sources

Data comes from UK public registers and official sources:

- HM Land Registry Price Paid Data (Open Government Licence)
- EPC register
- HMRC stamp duty rules (2026 bands)

Rents and listings come from what you supply until an authorised source is connected.

## Example queries

```
Analyse 47 Beeston Road, NG9 2EH — is it a good buy-to-let?
Screen this listing: [paste the particulars]
What are 2-bed flats going for in NG1 3AL?
```

## License

MIT. Free to use and modify.
