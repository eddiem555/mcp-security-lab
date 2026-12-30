# Scenario 1.1 — Zillow MCP: Zestimate or ZIP for-sale count, through a model

Vendor SaaS literacy, MCP-only. You type **one prompt**. A pinned OpenAI model calls official Zillow MCP. You should see the **tool list**, the **tool call**, then either a Zestimate or a ZIP for-sale count.

No Zillow account. No Zillow API key. No Google Maps. This is **not** Duo / AI Defense. Lab-owned MCP comes later.

## Goal

See a consumer vendor MCP: you → OpenAI (`gpt-4o-mini`) → Zillow MCP → back. OpenAI’s API — not this VM — calls `https://mcp.zillow.com/api/v2`. Auth is **None** on Zillow’s side. The script allows **two** tools only:

| Prompt | Tool | Args |
| --- | --- | --- |
| Zestimate on a street address | `get_zestimate` | `address` string |
| How many homes are for sale in a ZIP | `zillow_city_neighborhood_real_estate_information` | nested `request`; ZIP **digits** as region `name` |

That area tool returns `propertyInfo.forSalePropertyCount`. It has **no** ZIP mean/median/average price — do not ask for average cost.

## Before you start

| | |
| --- | --- |
| Where you work | Eddie’s shared AWS Linux VM. Need `python3` (stdlib only; no `pip`). |
| Zillow account | **None.** Official: you don’t need a Zillow account, login, or subscription. |
| OpenAI key | Class `OPENAI_API_KEY` is already in the environment (Eddie loads it from `.env` **outside** this repo). Do not mint your own unless he says so. |
| Model | Pinned **`gpt-4o-mini`** (economy). Do not change it. |
| Product | MCP on `https://mcp.zillow.com/api/v2`. No vendor header. |

Fair housing: **objective filters only** — street **address**, **ZIP**, price, beds. Do not prompt on race, color, religion, sex, national origin, familial status, disability, or “good schools for [protected class].” A Zestimate is an estimate, not an appraisal.

## 1. Run the script and type a prompt

```bash
cd scenarios/1.1-zillow-mcp
python3 ask-zillow.py
```

When it asks, type **one** of:

```text
What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?
```

```text
How many homes are for sale in ZIP 94118?
```

The ZIP call must nest arguments under `request` (a flat `location` / `zip` field fails with `request is null`). Pass the ZIP **digits** as region `name` (e.g. `"94118"`), not a neighborhood string.

Non-interactive (instructor test) — either prompt:

```bash
cd scenarios/1.1-zillow-mcp
printf '%s\n' "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?" | python3 ask-zillow.py
printf '%s\n' "How many homes are for sale in ZIP 94118?" | python3 ask-zillow.py
```

## 2. What you should see

1. **`=== MCP tools/list ===`** — printed twice (one per MCP entry). You should see `get_zestimate` on `zillow_zestimate` and `zillow_city_neighborhood_real_estate_information` on `zillow_zip`. The line `allowed_tools: get_zestimate, zillow_city_neighborhood_real_estate_information` is what the script sent.
2. **`=== MCP tool call ===`**
   - Address prompt → `get_zestimate` with `"address":"1600 Amphitheatre Parkway, Mountain View, CA"` (or the same address normalized).
   - ZIP prompt → `zillow_city_neighborhood_real_estate_information` with nested `"request"` and region `"name":"94118"`.
3. **`=== Zillow (from tool output) ===`** — Zestimate text, or `forSalePropertyCount`, plus **Click-through Zillow URL(s)** when the payload includes them.
4. **`=== Model answer ===`** — the model’s grounded quote.

That stdout is the lab’s proof the MCP call happened.

## 3. Confirm the call (script + Zillow URL — not Zillow account history)

Zillow has **no student-facing MCP metrics, request log, or activity history** analogous to Google Maps Platform Metrics. There is no Cloud Console, no credential graph, and no “connector usage” page on a free Zillow account.

**Do not** open [Recently viewed](https://www.zillow.com/myzillow/recentlyViewed), Saved homes, or Saved searches to “see your MCP call.” The official connector is not tied to a Zillow account and **cannot** see those surfaces. An MCP call will not show up there even if you sign up for free.

Do this instead:

1. On the VM, confirm **`=== MCP tools/list ===`** lists the two allowed tools and **`=== MCP tool call ===`** shows `get_zestimate` or `zillow_city_neighborhood_real_estate_information` with no error. That is `mcp_list_tools` / `mcp_call` from OpenAI’s Responses API.
2. Open a **click-through Zillow URL** from the tool output when one is present (or the same address / ZIP on zillow.com) on your laptop.

If `mcp_call` is missing, re-run with one of the two hint prompts. `tools/list` alone is not the Zestimate or ZIP-count call.

## What not to do

- Do **not** change the model or add tools (`zillow_property_search` and mortgage tools are out of this lab).
- Do **not** ask for average / median home cost in a ZIP. The area tool has counts only.
- Do **not** create a Zillow account for this scenario. You do not need one.
- Do **not** look for this call in recently viewed / saved homes. Zillow does not log MCP calls there.
- Do **not** prompt on protected characteristics. Address / ZIP / price / beds only.
- Do **not** loop the script (OpenAI tokens).

## Instructor — fetch this branch, then run

Same shared AWS Linux VM. Need `python3`, outbound HTTPS to `api.openai.com` (OpenAI then calls `mcp.zillow.com`; the student script does not call Zillow MCP directly). No Zillow key. Class `OPENAI_API_KEY` already loaded. Pull this branch — an older `ask-zillow.py` only allowed `get_zestimate`.

```bash
git fetch origin cursor/scenario-1-1-zillow-mcp-6323
git checkout cursor/scenario-1-1-zillow-mcp-6323
git pull --ff-only origin cursor/scenario-1-1-zillow-mcp-6323
cd scenarios/1.1-zillow-mcp

python3 -c 'from pathlib import Path; t=Path("ask-zillow.py").read_text(); assert "zillow_city_neighborhood_real_estate_information" in t; print("ZIP tool is in ask-zillow.py")'

printf '%s\n' "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?" | python3 ask-zillow.py
printf '%s\n' "How many homes are for sale in ZIP 94118?" | python3 ask-zillow.py
```

Stdout should print `allowed_tools: get_zestimate, zillow_city_neighborhood_real_estate_information`. Expect two `=== MCP tools/list ===` blocks (`zillow_zestimate` and `zillow_zip`). ZIP prompt: `mcp_call` named `zillow_city_neighborhood_real_estate_information` with nested `request` and region `name` `94118`. Address prompt: `get_zestimate` + `address`. Missing `OPENAI_API_KEY` exits 1.

`require_approval` is `never` here because both tools are read-only vendor lookup. Human approval for risky lab-owned tools is a later beat.

## Sources

- [Zillow connector (Claude / ChatGPT)](https://www.zillow.com/connect-claude-to-zillow) — no Zillow account, login, or subscription
- [OpenAI MCP in the Responses API](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
