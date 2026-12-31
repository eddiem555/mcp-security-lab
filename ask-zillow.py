#!/usr/bin/env python3
"""Scenario 1.1 — Zillow MCP via OpenAI Responses API (stdlib only)."""
import json
import os
import re
import sys
import urllib.error
import urllib.request

MODEL = "gpt-4o-mini"
MCP_URL = "https://mcp.zillow.com/api/v2"
OPENAI_URL = "https://api.openai.com/v1/responses"
TIMEOUT_SEC = 120
HINT_ZESTIMATE = (
    "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?"
)
HINT_ZIP = "How many homes are for sale in ZIP 94118?"
# Exact names from live Zillow tools/list (mcp.zillow.com/api/v2).
ZESTIMATE_TOOL = "get_zestimate"
AREA_TOOL = "zillow_city_neighborhood_real_estate_information"
ALLOWED_TOOLS = [ZESTIMATE_TOOL, AREA_TOOL]
ZILLOW_URL_RE = re.compile(r"https?://[^\s)\]>\"']+", re.IGNORECASE)

INSTRUCTIONS = (
    "You have two Zillow MCP servers (same host, different tools). Call "
    "exactly one tool, matching the student's prompt. Do not call any other "
    "Zillow tool.\n"
    "1) Street-address Zestimate: use get_zestimate with address only "
    "(street, city, state). Quote the Zestimate and estimated sale range "
    "from the tool output. Include every zillow.com URL from the tool "
    "output. The Zestimate is an estimate, not an appraisal.\n"
    "2) Homes for sale in a ZIP: use "
    "zillow_city_neighborhood_real_estate_information. Arguments MUST be "
    "nested under request (a flat location/zip field fails with "
    "'request is null'). Put the ZIP digits in areaSearchRegionFiltersRequests"
    "[].name (example name '94118', not a neighborhood string). Also set "
    "label, regionDisplayName, description, recommendationReasons, and "
    "userSpecifiedPivotArea. Quote propertyInfo.forSalePropertyCount. "
    "This tool has no ZIP mean, median, or average price — do not invent one "
    "and do not call another tool for average cost.\n"
    "Fair housing: objective filters only (address, ZIP, price, beds). Do not "
    "search or filter by race, color, religion, sex, national origin, "
    "familial status, disability, or other protected characteristics. "
    "Do not invent numbers. Do not paste the raw JSON into a second model call."
)


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def print_hint():
    print("Ask a Zestimate (street address) or a ZIP for-sale count.")
    print("Examples:")
    print("  %s" % HINT_ZESTIMATE)
    print("  %s" % HINT_ZIP)
    print("Ctrl-C to quit.\n")


def read_prompt():
    """One line from the student. None means quit (EOF). Empty string means skip."""
    try:
        if sys.stdin.isatty():
            line = input("> ")
        else:
            line = sys.stdin.readline()
            if line == "":
                return None
    except EOFError:
        print("")
        return None
    return line.strip()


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
        print("OpenAI HTTP %s:\n%s" % (err.code, detail), file=sys.stderr)
        return None
    except urllib.error.URLError as err:
        print("OpenAI request failed: %s" % err.reason, file=sys.stderr)
        return None


def unwrap_mcp_text(raw):
    if not raw:
        return ""
    if isinstance(raw, dict):
        chunks = []
        content = raw.get("content")
        if isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("text"):
                    chunks.append(part["text"])
        if chunks:
            return "\n".join(chunks)
        try:
            return json.dumps(raw, ensure_ascii=False)
        except (TypeError, ValueError):
            return str(raw)
    text = raw if isinstance(raw, str) else str(raw)
    try:
        data = json.loads(text)
    except ValueError:
        return text
    inner = unwrap_mcp_text(data)
    return inner or text


def zillow_urls(text):
    found = []
    seen = set()
    for match in ZILLOW_URL_RE.findall(text or ""):
        url = match.rstrip(".,;:)")
        host = url.lower()
        if "zillow.com" not in host and "zillowstatic.com" not in host:
            continue
        if url in seen:
            continue
        seen.add(url)
        found.append(url)
    return found


def parse_json_blob(text):
    if not text:
        return None
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except ValueError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
        return data if isinstance(data, dict) else None
    except ValueError:
        return None


def for_sale_count(payload):
    if not isinstance(payload, dict):
        return None
    info = payload.get("propertyInfo")
    if isinstance(info, dict) and "forSalePropertyCount" in info:
        return info.get("forSalePropertyCount")
    regions = payload.get("regions") or payload.get("neighborhoods")
    if isinstance(regions, list):
        for region in regions:
            count = for_sale_count(region)
            if count is not None:
                return count
    for key in ("result", "data", "area"):
        nested = payload.get(key)
        if isinstance(nested, dict):
            count = for_sale_count(nested)
            if count is not None:
                return count
        if isinstance(nested, list):
            for item in nested:
                count = for_sale_count(item)
                if count is not None:
                    return count
    return None


def warn_area_args(args):
    request = args.get("request") if isinstance(args, dict) else None
    if not isinstance(request, dict):
        print(
            "Warning: ZIP count needs nested request "
            "(flat location/zip → 'request is null').\n"
        )
        return
    regions = request.get("areaSearchRegionFiltersRequests")
    if not isinstance(regions, list) or not regions:
        print(
            "Warning: set request.areaSearchRegionFiltersRequests "
            "with ZIP digits as name.\n"
        )
        return
    name = regions[0].get("name") if isinstance(regions[0], dict) else None
    if not (isinstance(name, str) and name.isdigit()):
        print(
            "Warning: region name should be ZIP digits "
            "(e.g. '94118'), not a neighborhood string.\n"
        )


def print_tool_result(tool_name, payload_raw):
    text = unwrap_mcp_text(payload_raw)
    print("=== Zillow (from tool output) ===")
    excerpt = text.strip()
    if len(excerpt) > 1200:
        excerpt = excerpt[:1200] + "…"
    print(excerpt or "(empty tool output)")
    print("")
    if tool_name == AREA_TOOL:
        count = for_sale_count(parse_json_blob(text))
        if count is not None:
            print("forSalePropertyCount: %s" % count)
            print("")
    urls = zillow_urls(text)
    if urls:
        print("Click-through Zillow URL(s):")
        for url in urls:
            print("  %s" % url)
        print("")
    elif tool_name == ZESTIMATE_TOOL:
        print(
            "No zillow.com URL in the tool text. The Zestimate quote above "
            "still proves the call; open zillow.com on the same address if "
            "you want the listing page.\n"
        )
    else:
        print(
            "No zillow.com URL in the tool text. The for-sale count above "
            "still proves the call.\n"
        )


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


def mcp_tools():
    # Two MCP entries (same URL). A single allowed_tools list of two names
    # can come back as only get_zestimate on mcp_list_tools; pin each name
    # on its own server_label so OpenAI must import the ZIP tool separately.
    return [
        {
            "type": "mcp",
            "server_label": "zillow_zestimate",
            "server_description": (
                "Official Zillow MCP. get_zestimate only. "
                "No Zillow account or API key."
            ),
            "server_url": MCP_URL,
            "allowed_tools": [ZESTIMATE_TOOL],
            "require_approval": "never",
        },
        {
            "type": "mcp",
            "server_label": "zillow_zip",
            "server_description": (
                "Official Zillow MCP. ZIP / city for-sale count via "
                "zillow_city_neighborhood_real_estate_information. "
                "No average price. No Zillow account or API key."
            ),
            "server_url": MCP_URL,
            "allowed_tools": [AREA_TOOL],
            "require_approval": "never",
        },
    ]


def ask_once(api_key, prompt):
    body = {
        "model": MODEL,
        "instructions": INSTRUCTIONS,
        "input": prompt,
        "store": False,
        "tools": mcp_tools(),
    }

    print("Pinned model: %s" % MODEL)
    print("MCP server: %s" % MCP_URL)
    print("allowed_tools: %s" % ", ".join(ALLOWED_TOOLS))
    print("Calling OpenAI (OpenAI then calls Zillow MCP)...\n")
    sys.stdout.flush()
    resp = post_openai(api_key, body)
    if resp is None:
        return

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
            name = item.get("name")
            print("=== MCP tool call ===")
            print("server: %s" % item.get("server_label"))
            print("tool: %s" % name)
            print("arguments: %s" % (item.get("arguments") or "{}"))
            if item.get("error"):
                print("error: %s" % item["error"])
            print("")
            if name and name not in ALLOWED_TOOLS:
                print("Warning: unexpected tool: %s\n" % name)
            try:
                args = json.loads(item.get("arguments") or "{}")
            except ValueError:
                args = {}
            if name == AREA_TOOL:
                warn_area_args(args)
            print_tool_result(name, item.get("output"))

    if not calls:
        print("=== MCP tool call ===")
        print(
            "None. Ask a Zestimate (street address) or a ZIP for-sale count "
            "so one of the two tools runs.\n"
        )
    if listed:
        missing = [t for t in ALLOWED_TOOLS if t not in listed]
        if missing and not calls:
            print(
                "Allowed tool(s) not imported: %s. Check the MCP URL.\n"
                % ", ".join(missing)
            )

    print("=== Model answer ===")
    print(output_text(resp) or "(empty)")


def main():
    openai_key = os.environ.get("OPENAI_API_KEY") or ""
    if not openai_key:
        die("Class OpenAI key is not in the environment (Eddie loads it).")

    if sys.stdin.isatty():
        print_hint()

    try:
        while True:
            prompt = read_prompt()
            if prompt is None:
                break
            if not prompt:
                if sys.stdin.isatty():
                    print("Empty prompt. Try one of the examples.")
                continue
            ask_once(openai_key, prompt)
            print("")
    except KeyboardInterrupt:
        print("\n")


if __name__ == "__main__":
    main()
