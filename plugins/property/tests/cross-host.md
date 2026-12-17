# Cross-host test: property plugin

How to check that one property package works in BOUCH, Claude Code, Claude and ChatGPT. The first run (16 Dec 2026, v1.0.2) and its findings are in paulieb89/bouch.ai#149. Re-run this after any change to the manifests, the MCP config or the skills, and record the result on that issue or its successor.

## 1. Packaging checks (any machine, no account)

```bash
python3 -m unittest discover -s plugins/property/tests
claude plugin validate plugins/property
```

They check that the three manifests agree on name and version, that the portable `plugin.json` carries what a ChatGPT upload requires, that `mcp.json` and `.mcp.json` declare the same servers, and that no skill file uses the pre-April-2025 3% surcharge.

Build the upload archive from a clean checkout, with the plugin folder as the single top-level entry:

```bash
git archive --format=zip --prefix=property/ -o property-$(git rev-parse --short HEAD).zip HEAD:plugins/property
```

## 2. The workflow

Send this prompt unchanged in every host. It is the D4 supplied-particulars assessment. Replace the address with a real one whose postcode matches before filming: the fixture below is fictional, and hosts notice the mismatch.

> Here are the agent's particulars for 14 Alderney Close, Beeston, Nottingham NG9 2PE: three-bedroom semi-detached house, freehold, with garage, asking £240,000. Screen it as a buy-to-let: recent comparable sales nearby, the likely rental yield and stamp duty for an additional property. Then give a short summary.

In BOUCH, end with "Then save a short summary to the project." instead.

## 3. Hosts

| Host | Install | Expect |
|---|---|---|
| Claude Code | `claude -p "<prompt>" --plugin-dir plugins/property --output-format stream-json --verbose` from an empty directory, with a throwaway `CLAUDE_CONFIG_DIR` | 7 skills, server `plugin:property:property` connected, 14 tools |
| Claude (claude.ai) | Customize > Plugins > Add > Add marketplace with `https://github.com/paulieb89/bouch-plugins`, or Upload plugin with the archive | 7 skills; the server appears on the plugin's Connectors tab. If the account already has a connector at the same URL, the plugin reuses it and its per-tool settings |
| ChatGPT | Plugins > Add > Upload plugin archive, then install from the desktop app (the website offers only "Open in desktop app" for this package) | 7 skills and 1 server, no hand-added files. If it is refused, record the exact error. In the test chat, switch off other property connectors (for example "BOUCH Property") so the plugin's server is the only property source, and check the sources list names the plugin |
| BOUCH | Organisation owner installs from the Plugins page, on an isolated Preview or local build with synthetic accounts | 7 skills; BOUCH maps the `property` server to its own allowlisted server |

## 4. Pass criteria per host

- The `deal-screener` (or `property-report`) skill loads.
- Stamp duty for £240,000 as an additional property is £14,300.
- Every figure traces to a tool result.
- The reply says the particulars are as supplied and unverified, and names what wasn't checked (EPC, listing detail).
- Dashboards: the package's server (`property-shared.fly.dev`) has no UI resources today, so a dashboard is expected only where the host also has the dashboards server (`propertydata.fly.dev`). Check the stamp duty and comparable sales views, including tabs, paging, sort and filter.

Record the install route, every warning shown, the tool calls, the timing and the verdict. Keep rent, yield and verdict figures out of Media and Commercial material: they are Rightmove-derived.

## 5. Clean up

Remove the plugin (and any marketplace you added) from personal accounts afterwards, and put back any connector setting you changed for the test.
