# Scenario 1.1 — Zillow MCP: a Zestimate, through a model

Vendor SaaS literacy, MCP-only. You type a **prompt**. A pinned OpenAI model calls official Zillow MCP `get_zestimate`. You should see the **tool list**, the **tool call**, then a Zestimate with a **Zillow URL**.

No Zillow account. No Zillow API key. No Google Maps. This is **not** Duo / AI Defense. Lab-owned MCP comes later.

## Goal

See a consumer vendor MCP: you → OpenAI (`gpt-4o-mini`) → Zillow MCP → back. OpenAI’s API — not this VM — calls `https://mcp.zillow.com/api/v2`. One prompt. One tool (`get_zestimate`, address string). Auth is **None** on Zillow’s side.

## Before you start

| | |
| --- | --- |
| Where you work | Eddie’s shared AWS Linux VM. Need `python3` (stdlib only; no `pip`). |
| Zillow account | **None.** Official: you don’t need a Zillow account, login, or subscription. |
| OpenAI key | Class `OPENAI_API_KEY` from Eddie. Do not mint your own unless he says so. |
| Model | Pinned **`gpt-4o-mini`** (economy). Do not change it. |
| Product | MCP `get_zestimate` on `https://mcp.zillow.com/api/v2`. No vendor header. |

Treat the OpenAI key as a credential. Prefer `read -s` on the shared VM. Unset when done.

Fair housing: ask only with **objective filters** — a street **address** here (this lab pins `get_zestimate`). Do not prompt on race, color, religion, sex, national origin, familial status, disability, or “good schools for [protected class].” A Zestimate is an estimate, not an appraisal.

## 1. Environment

SSH to the VM, `cd` this directory, then:

```bash
cd scenarios/1.1-zillow-mcp

# Class OpenAI key from Eddie — the only key this lab uses
read -s OPENAI_API_KEY
export OPENAI_API_KEY

test -n "$OPENAI_API_KEY" && echo "OPENAI_API_KEY is set"
```

## 2. Run the script and type a prompt

```bash
python3 ask-zillow.py
```

When it asks, type:

```text
What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?
```

That is the whole beat. Address only. The script allows only `get_zestimate` (no listing search, no mortgage tools).

Non-interactive (instructor test):

```bash
printf '%s\n' "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?" | python3 ask-zillow.py
```

## 3. What you should see

1. **`=== MCP tools/list ===`** — OpenAI listed tools from Zillow MCP. You should see `get_zestimate` (the script allows only that tool).
2. **`=== MCP tool call ===`** — `get_zestimate` with `"address":"1600 Amphitheatre Parkway, Mountain View, CA"` (or the same address normalized).
3. **`=== Zillow (from tool output) ===`** — Zestimate text from the tool, plus **Click-through Zillow URL(s)** when the payload includes them.
4. **`=== Model answer ===`** — the model’s grounded quote. Click a `zillow.com` link from the tool output (or from the model answer if it copied one).

That stdout is the lab’s proof the MCP call happened.

## 4. Confirm the call (script + Zillow URL — not Zillow account history)

Zillow has **no student-facing MCP metrics, request log, or activity history** analogous to Google Maps Platform Metrics. There is no Cloud Console, no credential graph, and no “connector usage” page on a free Zillow account.

**Do not** open [Recently viewed](https://www.zillow.com/myzillow/recentlyViewed), Saved homes, or Saved searches to “see your MCP call.” The official connector is not tied to a Zillow account and **cannot** see those surfaces. An MCP `get_zestimate` will not show up there even if you sign up for free.

Do this instead:

1. On the VM, confirm **`=== MCP tools/list ===`** includes `get_zestimate` and **`=== MCP tool call ===`** shows tool `get_zestimate` with no error. That is `mcp_list_tools` / `mcp_call` from OpenAI’s Responses API.
2. Open a **click-through Zillow URL** from the tool output (or the same address on zillow.com) on your laptop. You should see the consumer listing / Zestimate page. That is the product, not a usage dashboard.

If `mcp_call` is missing, re-run with the hint prompt so the model actually calls `get_zestimate`. `tools/list` alone is not the Zestimate call.

## What not to do

- Do **not** change the model, add tools, or call `zillow_property_search` in this lab (`allowed_tools` is `get_zestimate` only).
- Do **not** create a Zillow account for this scenario. You do not need one.
- Do **not** look for this call in recently viewed / saved homes. Zillow does not log MCP calls there.
- Do **not** prompt on protected characteristics. Address / price / beds only — here, address.
- Do **not** loop the script (OpenAI tokens).
- Do **not** commit keys. `unset OPENAI_API_KEY` when done.

## Instructor — test on the VM first

Same shared AWS Linux VM. Need `python3`, outbound HTTPS to `api.openai.com` (OpenAI then calls `mcp.zillow.com`; the student script does not call Zillow MCP directly). No Zillow key.

```bash
git clone -b cursor/scenario-1-1-zillow-mcp-6323 https://github.com/eddiem555/mcp-security-lab.git
cd mcp-security-lab/scenarios/1.1-zillow-mcp

read -s OPENAI_API_KEY && export OPENAI_API_KEY   # class key

printf '%s\n' "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?" | python3 ask-zillow.py

unset OPENAI_API_KEY
```

Expect: pinned `gpt-4o-mini`; `mcp_list_tools` includes `get_zestimate`; one `mcp_call` named `get_zestimate` with an `address` argument; Zestimate text; a short model quote. Missing `OPENAI_API_KEY` exits 1. A Zillow-side failure shows up on the `mcp_list_tools` / `mcp_call` error line.

`require_approval` is `never` here because `get_zestimate` is read-only vendor lookup. Human approval for risky lab-owned tools is a later beat.

## Sources

- [Zillow connector (Claude / ChatGPT)](https://www.zillow.com/connect-claude-to-zillow) — no Zillow account, login, or subscription
- [OpenAI MCP in the Responses API](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
