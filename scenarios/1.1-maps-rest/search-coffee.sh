#!/usr/bin/env bash
# Scenario 1.1 — Maps Experience agent tools REST (searchText).
# Coffee shops near Golden Gate Park. Essentials defaults only (no Pro options).
set -euo pipefail

if [[ -z "${GOOGLE_MAPS_API_KEY:-}" ]]; then
  echo "Set GOOGLE_MAPS_API_KEY to your Maps Demo Key (personal Gmail)." >&2
  echo "Mint it at https://developers.google.com/maps/demo-key while signed into Gmail, not cisco.com." >&2
  echo "Then:  read -s GOOGLE_MAPS_API_KEY && export GOOGLE_MAPS_API_KEY" >&2
  exit 1
fi

# Fixed URL and body. Do not add pageSize or includeExtendedDetails (Pro).
# Header auth (not ?key=) so the key stays out of the URL.
# No --fail: older Amazon Linux curl still prints error JSON on 4xx.
curl -sS -X POST \
  -H "Content-Type: application/json" \
  -H "X-Goog-Api-Key: ${GOOGLE_MAPS_API_KEY}" \
  -d '{"textQuery":"coffee shops near Golden Gate Park"}' \
  "https://mapstools.googleapis.com/v1:searchText"
echo
