# Scenario 1.2 — Google Maps MCP: same coffee search, through a model

Vendor SaaS literacy, MCP half. Same product and query as [Scenario 1.1](../1.1-maps-rest/README.md), but you type a **prompt** instead of POSTing REST yourself. A pinned OpenAI model calls official Maps MCP `search_places`. You should see the **tool call**, then cafés with **Maps links**.

This is **not** Duo / AI Defense. Lab-owned MCP comes later.

## Goal

See that MCP is the same Maps search as 1.1 (`search_places` ≡ REST `searchText`), with snake_case arguments (`text_query`) and the same Demo Key header. OpenAI’s API — not this VM — calls `https://mapstools.googleapis.com/mcp`. One prompt. One tool.

## Before you start

| | |
| --- | --- |
| Where you work | Eddie’s shared AWS Linux VM. Need `python3` (stdlib only; no `pip`). |
| Maps key | Same personal Gmail **Maps Demo Key** as 1.1. Still **100/day**, still **not cisco.com**. |
| OpenAI key | Class `OPENAI_API_KEY` from Eddie. Do not mint your own unless he says so. |
| Model | Pinned **`gpt-4o-mini`** (economy). Do not change it. |
| Product | MCP `search_places` on `https://mapstools.googleapis.com/mcp`. Header `X-Goog-Api-Key`. Not Places API (New). |

Treat both keys as credentials. Prefer `read -s` on the shared VM. Unset when done.

## 1. Environment

SSH to the VM, `cd` this directory, then:

```bash
cd scenarios/1.2-maps-mcp

# Maps Demo Key (personal Gmail) — reuse 1.1 if still set
test -n "$GOOGLE_MAPS_API_KEY" || { read -s GOOGLE_MAPS_API_KEY; export GOOGLE_MAPS_API_KEY; }

# Class OpenAI key from Eddie
read -s OPENAI_API_KEY
export OPENAI_API_KEY

test -n "$GOOGLE_MAPS_API_KEY" && test -n "$OPENAI_API_KEY" && echo "both keys are set"
```

## 2. Run the script and type a prompt

```bash
python3 ask-maps.py
```

When it asks, type:

```text
coffee shops near Golden Gate Park
```

That is the whole beat. Do not ask for “ten spots,” reviews, or signature drinks (`page_size` > 5 or `include_extended_details` → **Pro**). The script allows only `search_places` (no `search_along_route`).

Non-interactive (instructor test):

```bash
printf '%s\n' 'coffee shops near Golden Gate Park' | python3 ask-maps.py
```

## 3. What you should see

1. **`=== MCP tools/list ===`** — OpenAI listed tools from Maps MCP. You should see `search_places` (the script allows only that tool).
2. **`=== MCP tool call ===`** — `search_places` with `"text_query":"coffee shops near Golden Gate Park"` (snake_case; 1.1 REST used `textQuery`).
3. **`=== Cafés (from Maps tool output) ===`** — summary plus `placeUrl` and **Google Maps** attribution, same fields as 1.1.
4. **`=== Model answer ===`** — the model’s grounded list. Click a Maps link.

1.1 was raw JSON from the VM. 1.2 is: you → OpenAI (`gpt-4o-mini`) → Maps MCP → back. REST and MCP each count as one Demo Key request.

## 4. Confirm the call used *your* Demo Key

The script proves a `search_places` call happened. To prove it was **your** key, check Google’s usage for that credential — not consumer Google Maps.

**Do not** look at [maps.google.com](https://maps.google.com) search history, Your Timeline, or your Maps app. Those are consumer Maps. They do not list Maps Platform API / MCP calls.

Do this on your **laptop**, signed into the **same personal Gmail** that minted the key (not cisco.com). Cloud Console is a separate Google Cloud site. **[developers.google.com/maps/demo-key](https://developers.google.com/maps/demo-key) is only the mint page** (docs article + blue **Get a Demo Key**). It has **no** Cloud Console link and **no** request log. Leave that tab; open Console yourself.

1. In a new tab, open [Google Cloud Console](https://console.cloud.google.com/) (or jump straight to [Maps Platform credentials](https://console.cloud.google.com/google/maps-apis/credentials) or [Maps Platform Metrics](https://console.cloud.google.com/google/maps-apis/metrics)). Sign in with that Gmail if asked.
2. Use the project picker (top bar) to select the project that holds your Demo Key. Google associates a project when you mint the key. If you have other Cloud projects, pick that one — not a billed production project. Google may also have **emailed** retrieve-the-key instructions after minting; that mail is not a link on the demo-key docs page.
3. **Google Maps Platform → Keys & Credentials**  
   (`https://console.cloud.google.com/google/maps-apis/credentials`). Confirm your Demo Key is listed. **Show key** only to match the last few characters of `GOOGLE_MAPS_API_KEY`. Do not paste the full key into chat or the VM transcript.
4. **Google Maps Platform → Metrics**  
   (`https://console.cloud.google.com/google/maps-apis/metrics`). Set a short window (last 1 hour or today). Group or filter by **Credential** so the traffic is tied to *that* key, not the whole project. Look for **Maps Experience agent tools** (formerly Maps Grounding Lite) — that is `search_places` / `searchText`, REST and MCP. You should see request count go up after a successful 1.2 run (and after 1.1, which uses the same product and 100/day bucket). Metrics can lag by several minutes; refresh once.
5. Optional: **Google Maps Platform → Quotas** for that API (`https://console.cloud.google.com/google/maps-apis/quotas`). Demo Keys are **100 requests/day** per supported API, then pause. A bump toward that daily cap is another check. Production 300 QPM limits on a billed project are a different path.

If Metrics stays at zero, wait a few minutes, confirm the Gmail/project, and confirm the script printed a `search_places` `mcp_call` with no error. `tools/list` is not the billed search; the `mcp_call` is. OpenAI called Maps with **your** `X-Goog-Api-Key`; usage still lands on **your** Demo Key, not Eddie’s OpenAI project.

## 5. Attribution

Show Maps sources immediately after the grounded list: `places[].attribution` and `googleMapsLinks.placeUrl` from the **tool output**, not a paraphrase with the links stripped. Do not paste Maps JSON into another model.

## What not to do

- Do **not** change the model, add tools, or set Pro fields.
- Do **not** loop the script (OpenAI tokens + Maps 100/day).
- Do **not** mint the Maps key on cisco.com.
- Do **not** look for this call in maps.google.com history — use Cloud Console Metrics (section 4).
- Do **not** commit keys. `unset OPENAI_API_KEY GOOGLE_MAPS_API_KEY` when done.

## Instructor — test on the VM first

Same AWS Linux VM as 1.1. Need `python3`, outbound HTTPS to `api.openai.com` (OpenAI then calls `mapstools.googleapis.com`; the VM does not call Maps MCP directly).

```bash
git clone -b cursor/scenario-1-2-maps-mcp-18a9 https://github.com/eddiem555/mcp-security-lab.git
cd mcp-security-lab/scenarios/1.2-maps-mcp

read -s GOOGLE_MAPS_API_KEY && export GOOGLE_MAPS_API_KEY   # personal Gmail Demo Key
read -s OPENAI_API_KEY && export OPENAI_API_KEY             # class key

printf '%s\n' 'coffee shops near Golden Gate Park' | python3 ask-maps.py

unset OPENAI_API_KEY GOOGLE_MAPS_API_KEY
```

Expect: pinned `gpt-4o-mini`; `mcp_list_tools` includes `search_places`; one `mcp_call` named `search_places`; café `placeUrl`s; a short model list. Missing env vars exit 1. A Maps-key failure shows up on the `mcp_list_tools` / `mcp_call` error line.

Then on your laptop (same Gmail as the Demo Key): open **https://console.cloud.google.com/google/maps-apis/metrics** yourself (the demo-key docs page has no Console link). Section **4** — group by **Credential**. Not maps.google.com. Metrics can lag.

`require_approval` is `never` here because `search_places` is read-only vendor search. Human approval for risky lab-owned tools is a later beat.

## Sources

- [Maps Experience agent tools](https://developers.google.com/maps/ai/maps-experience-agent-tools) (MCP URL; REST twin)
- [Search places](https://developers.google.com/maps/ai/maps-experience-agent-tools/search-places) (`search_places` / `searchText`)
- [OpenAI MCP in the Responses API](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
- [Maps Demo Key](https://developers.google.com/maps/demo-key) (mint only: **Get a Demo Key** — no Console link on that page)
- [Google Maps Platform Reporting](https://developers.google.com/maps/reporting-and-monitoring/reporting) (Metrics, group by credential)
