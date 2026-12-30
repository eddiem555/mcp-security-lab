#!/usr/bin/env python3
"""Scenario 1.2 — Maps MCP via OpenAI Responses API (stdlib only)."""
import json
import os
import sys
import urllib.error
import urllib.request

MODEL = "gpt-4o-mini"
MCP_URL = "https://mapstools.googleapis.com/mcp"
OPENAI_URL = "https://api.openai.com/v1/responses"
TIMEOUT_SEC = 120

INSTRUCTIONS = (
    "Use the google_maps MCP tool search_places for Google Maps place search. "
    "Call it with text_query only. Do not set page_size (default 5). "
    "Do not set include_extended_details. Do not call any other Maps tool. "
    "After the tool returns, list each café from the result with its "
    "googleMapsLinks.placeUrl and attribution title/url. "
    "Do not invent places. Do not paste the raw JSON into a second model call."
)


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read_prompt():
    hint = "coffee shops near Golden Gate Park"
    if sys.stdin.isatty():
        print("Ask the model a Maps question.")
        print("Type this (or similar): %s" % hint)
        try:
            prompt = input("> ").strip()
        except EOFError:
            die("No prompt.")
    else:
        prompt = sys.stdin.readline().strip()
    if not prompt:
        die("Empty prompt. Try: %s" % hint)
    return prompt


def post_openai(api_key, body):
    req = urllib.request.Request(
        OPENAI_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer %s" % api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        die("OpenAI HTTP %s:\n%s" % (err.code, detail))
    except urllib.error.URLError as err:
        die("OpenAI request failed: %s" % err.reason)


def unwrap_mcp_json(raw):
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if isinstance(data, dict) and "places" in data:
        return data
    if isinstance(data, dict) and isinstance(data.get("content"), list):
        for part in data["content"]:
            text = part.get("text") if isinstance(part, dict) else None
            if not text:
                continue
            inner = unwrap_mcp_json(text)
            if inner:
                return inner
    return data if isinstance(data, dict) else None


def output_text(resp):
    if resp.get("output_text"):
        return resp["output_text"]
    chunks = []
    for item in resp.get("output") or []:
        if item.get("type") != "message":
            continue
        for part in item.get("content") or []:
            if part.get("type") in ("output_text", "text") and part.get("text"):
                chunks.append(part["text"])
    return "\n".join(chunks)


def print_places(payload):
    places = payload.get("places") if isinstance(payload, dict) else None
    if not places:
        return
    print("=== Cafés (from Maps tool output) ===")
    summary = payload.get("summary")
    if summary:
        print(summary)
        print("")
    for i, place in enumerate(places):
        links = place.get("googleMapsLinks") or {}
        attr = place.get("attribution") or {}
        print("[%s] Maps: %s" % (i, links.get("placeUrl") or "(no placeUrl)"))
        title = attr.get("title") or ""
        url = attr.get("url") or ""
        if title or url:
            print("    Attribution: %s %s" % (title, url))
    print("")


def main():
    openai_key = os.environ.get("OPENAI_API_KEY") or ""
    maps_key = os.environ.get("GOOGLE_MAPS_API_KEY") or ""
    if not openai_key:
        die("Set OPENAI_API_KEY (class key from Eddie).")
    if not maps_key:
        die(
            "Set GOOGLE_MAPS_API_KEY to your Maps Demo Key (personal Gmail).\n"
            "Mint it at https://developers.google.com/maps/demo-key "
            "while signed into Gmail, not cisco.com."
        )

    prompt = read_prompt()
    body = {
        "model": MODEL,
        "instructions": INSTRUCTIONS,
        "input": prompt,
        "store": False,
        "tools": [
            {
                "type": "mcp",
                "server_label": "google_maps",
                "server_description": (
                    "Official Google Maps Experience agent tools. "
                    "search_places only."
                ),
                "server_url": MCP_URL,
                "headers": {"X-Goog-Api-Key": maps_key},
                "allowed_tools": ["search_places"],
                "require_approval": "never",
            }
        ],
    }

    print("Pinned model: %s" % MODEL)
    print("MCP server: %s" % MCP_URL)
    print("Calling OpenAI (OpenAI then calls Maps MCP)...\n")
    sys.stdout.flush()
    resp = post_openai(openai_key, body)

    calls = 0
    listed = []
    for item in resp.get("output") or []:
        kind = item.get("type")
        if kind == "mcp_list_tools":
            names = [t.get("name") for t in (item.get("tools") or [])]
            listed.extend(names)
            print("=== MCP tools/list ===")
            print("server: %s" % item.get("server_label"))
            print("tools: %s" % (", ".join(names) if names else "(none)"))
            if item.get("error"):
                print("error: %s" % item["error"])
            print("")
        elif kind == "mcp_call":
            calls += 1
            print("=== MCP tool call ===")
            print("server: %s" % item.get("server_label"))
            print("tool: %s" % item.get("name"))
            print("arguments: %s" % (item.get("arguments") or "{}"))
            if item.get("error"):
                print("error: %s" % item["error"])
            print("")
            try:
                args = json.loads(item.get("arguments") or "{}")
            except ValueError:
                args = {}
            if args.get("page_size", 0) > 5 or args.get("include_extended_details"):
                print(
                    "Warning: Pro option in the tool arguments. "
                    "This lab should omit page_size and include_extended_details.\n"
                )
            print_places(unwrap_mcp_json(item.get("output")))

    if not calls:
        print("=== MCP tool call ===")
        print("None. Ask for coffee shops near Golden Gate Park so search_places runs.\n")
    if listed and "search_places" not in listed and not calls:
        print("search_places was not imported. Check the Maps Demo Key.\n")

    print("=== Model answer ===")
    print(output_text(resp) or "(empty)")


if __name__ == "__main__":
    main()
