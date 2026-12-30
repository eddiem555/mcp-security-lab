# Scenario 1.1 — Google Maps REST: coffee near Golden Gate Park

Vendor SaaS literacy, REST half. You will mint a **Maps Demo Key**, set it as an environment variable on Eddie’s shared AWS Linux VM, and run a tiny `curl` script that POSTs one Text Search to Maps Experience agent tools.

Next: [Scenario 1.2](../1.2-maps-mcp/README.md) — same search through Maps MCP.

## Goal

See the JSON Google returns for “coffee shops near Golden Gate Park”: an AI-written **summary** of about five cafés, structured **places** with Maps links, and **attribution** you must show. One request. No Node, no Python, no extra packages.

## Before you start

| | |
| --- | --- |
| Where you work | Eddie’s shared AWS Linux VM (`bash` + `curl` are enough). |
| Key | Personal Gmail **Maps Demo Key** — [developers.google.com/maps/demo-key](https://developers.google.com/maps/demo-key). No Cloud project, no credit card. |
| Account | Sign in with **@gmail.com**. **Cisco / Google Workspace accounts are ineligible.** If the page refuses you, you are on cisco.com — switch to Gmail. |
| Quota | **100 requests/day** per supported API, then pause (no charges). Do not loop the script. |
| Product | `POST https://mapstools.googleapis.com/v1:searchText` — Maps Experience agent tools. Not Places API (New) on `places.googleapis.com`. |

Treat the Demo Key as a personal credential. Do not paste it into Slack, the repo, or a ticket. On a shared VM, prefer `read -s` (below) so the key is less likely to land in `~/.bash_history`.

## 1. Get a Maps Demo Key

1. On your laptop, open [Get a Maps Demo Key](https://developers.google.com/maps/demo-key).
2. Confirm the Google account in the corner is **personal Gmail**, not your Cisco Workspace login.
3. Accept the Demo Key terms and copy the key (it looks like `AIza…`).
4. Google also emails instructions to retrieve it later from Cloud Console.

## 2. Set the environment variable

SSH to the lab VM, clone or `cd` into this repo, then in **this** shell:

```bash
cd scenarios/1.1-maps-rest
read -s GOOGLE_MAPS_API_KEY
export GOOGLE_MAPS_API_KEY
```

Paste the key, press Enter (nothing is echoed), then export it. Confirm it is set without printing the value:

```bash
test -n "$GOOGLE_MAPS_API_KEY" && echo "GOOGLE_MAPS_API_KEY is set"
```

## 3. Run the script

```bash
chmod +x search-coffee.sh
./search-coffee.sh
```

That is one `POST` with body `{"textQuery":"coffee shops near Golden Gate Park"}` and header `X-Goog-Api-Key`. The script omits `pageSize` and `includeExtendedDetails` so the call stays on the **Essentials** SKU (default: up to 5 places, no extended review/menu details).

Optional pretty-print if `jq` happens to be installed: `./search-coffee.sh | jq .`

## 4. What you should see

Place **names** live in `summary`, not a `name` field on each place. Citations like `[0]` map to `places[0]`. Maps links and attribution are on each `places[]` entry.

| Field | What it is |
| --- | --- |
| `summary` | Short grounded write-up of ~5 cafés (stars, address, price). Names are here. |
| `places[].id` / `places[].place` | Place ID and resource name `places/{id}`. |
| `places[].location` | `latitude` / `longitude`. |
| `places[].googleMapsLinks.placeUrl` | Open this in a browser — the café in Google Maps. |
| `places[].googleMapsLinks.directionsUrl` / `reviewsUrl` / `photosUrl` | Other Maps deep links. |
| `places[].attribution.title` / `.url` | Required Google Maps source. Show these immediately after the summary. |
| `contentToken` | Preview token for Places UI Kit. Ignore it in this lab. |

Shape (placeholders only — your cafés and URLs will differ):

```json
{
  "summary": "Here are coffee shops near Golden Gate Park: Example Café [0] (4.6★ · 123 Foo St · $$) …",
  "places": [
    {
      "place": "places/ChIJ…",
      "id": "ChIJ…",
      "location": { "latitude": 37.77, "longitude": -122.45 },
      "googleMapsLinks": {
        "placeUrl": "https://maps.google.com/?cid=…",
        "directionsUrl": "https://www.google.com/maps/dir/…",
        "reviewsUrl": "https://www.google.com/maps/place/…",
        "photosUrl": "https://www.google.com/maps/place/…",
        "writeAReviewUrl": "https://www.google.com/maps/place/…"
      },
      "attribution": {
        "title": "Google Maps",
        "url": "https://www.google.com/maps/…"
      }
    }
  ],
  "contentToken": "…"
}
```

Click one `placeUrl`. You should land on that café in Google Maps.

## 5. Attribution

Maps Experience agent tools results must show Google Maps sources **immediately after** the grounded summary, viewable in one step. In this shell lab that means: read `summary`, then each `places[].attribution` (`title` + `url`) and `googleMapsLinks.placeUrl`. Do not strip those fields. Do not paste the JSON into an LLM to “summarize it again” (Google Maps content must not be cached into a model).

Docs: [Attribution requirements](https://developers.google.com/maps/ai/maps-experience-agent-tools#attribution-requirements-for-google-maps-sources) · [Text attribution guidelines](https://developers.google.com/maps/ai/maps-experience-agent-tools/attribution).

## What not to do

- Do **not** add `pageSize` greater than 5 or `includeExtendedDetails: true` — those are **Pro** options. A billed Cloud key would jump SKUs; the Demo Key still pauses at 100/day, but the class stays on the documented Essentials path.
- Do **not** call this in a loop or from a wrapper that retries on success.
- Do **not** mint the key while signed into cisco.com.
- Do **not** commit `.env` files or the key. Unset when you are done: `unset GOOGLE_MAPS_API_KEY`.

## Instructor — test on the VM first

Eddie hosts the shared AWS Linux VM and should run this once before class.

1. SSH to the VM. Need `bash`, `curl`, and outbound HTTPS to `mapstools.googleapis.com`.
2. Clone this branch (or `main` after merge):

   ```bash
   git clone https://github.com/eddiem555/mcp-security-lab.git
   cd mcp-security-lab/scenarios/1.1-maps-rest
   ```

3. Mint a Demo Key on **personal Gmail** at [developers.google.com/maps/demo-key](https://developers.google.com/maps/demo-key). Cisco Workspace is often ineligible.
4. `read -s GOOGLE_MAPS_API_KEY && export GOOGLE_MAPS_API_KEY`
5. `./search-coffee.sh` — expect HTTP 200 JSON with `summary`, up to five `places[]`, `googleMapsLinks.placeUrl`, and `attribution`.
6. Open one `placeUrl` in a browser.
7. `unset GOOGLE_MAPS_API_KEY`

Without the env var the script exits 1 and prints the Gmail mint URL. A bad key, Workspace-ineligible key, or daily pause still prints Google’s error JSON (`curl -sS` does not hide the body).

## Sources

- [Maps Experience agent tools](https://developers.google.com/maps/ai/maps-experience-agent-tools) (REST table; `searchText` coffee example)
- [Search places](https://developers.google.com/maps/ai/maps-experience-agent-tools/search-places) (options, Pro fields, response)
- [Maps Demo Key](https://developers.google.com/maps/demo-key) (personal Gmail, Workspace ineligible, 100/day)
