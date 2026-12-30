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
HINT = "What's the Zestimate for 1600 Amphitheatre Parkway, Mountain View, CA?"
ZILLOW_URL_RE = re.compile(r"https?://[^\s)\]>\"']+", re.IGNORECASE)

INSTRUCTIONS = (
    "Use the zillow MCP tool get_zestimate. Call it with address only — "
    "a street address, city, and state. Do not call any other Zillow tool. "
    "Do not search or filter by race, color, religion, sex, national origin, "
    "familial status, disability, or other protected characteristics. "
    "After the tool returns, quote the Zestimate and estimated sale range "
    "from the tool output. Include every zillow.com URL from the tool "
    "output so the student can open Zillow. The Zestimate is an estimate, "
    "not an appraisal. Do not invent numbers. Do not paste the raw JSON "
    "into a second model call."
)


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read_prompt():
    if sys.stdin.isatty():
        print("Ask the model for a Zestimate on a specific U.S. street address.")
        print("Objective filters only (this lab: address).")
        print("Type this (or similar): %s" % HINT)
        try:
            prompt = input("> ").strip()
        except EOFError:
            die("No prompt.")
    else:
        prompt = sys.stdin.readline().strip()
    if not prompt:
        die("Empty prompt. Try: %s" % HINT)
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


def print_tool_result(payload_raw):
    text = unwrap_mcp_text(payload_raw)
    print("=== Zillow (from tool output) ===")
    excerpt = text.strip()
    if len(excerpt) > 1200:
        excerpt = excerpt[:1200] + "…"
    print(excerpt or "(empty tool output)")
    print("")
    urls = zillow_urls(text)
    if urls:
        print("Click-through Zillow URL(s):")
        for url in urls:
            print("  %s" % url)
        print("")
    else:
        print(
            "No zillow.com URL in the tool text. The Zestimate quote above "
            "still proves the call; open zillow.com on the same address if "
            "you want the listing page.\n"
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


def main():
    openai_key = os.environ.get("OPENAI_API_KEY") or ""
    if not openai_key:
        die("Set OPENAI_API_KEY (class key from Eddie).")

    prompt = read_prompt()
    body = {
        "model": MODEL,
        "instructions": INSTRUCTIONS,
        "input": prompt,
        "store": False,
        "tools": [
            {
                "type": "mcp",
                "server_label": "zillow",
                "server_description": (
                    "Official Zillow MCP. get_zestimate only. "
                    "No Zillow account or API key."
                ),
                "server_url": MCP_URL,
                "allowed_tools": ["get_zestimate"],
                "require_approval": "never",
            }
        ],
    }

    print("Pinned model: %s" % MODEL)
    print("MCP server: %s" % MCP_URL)
    print("Calling OpenAI (OpenAI then calls Zillow MCP)...\n")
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
            if item.get("name") and item.get("name") != "get_zestimate":
                print(
                    "Warning: this lab pins get_zestimate only. "
                    "Unexpected tool: %s\n" % item.get("name")
                )
            print_tool_result(item.get("output"))

    if not calls:
        print("=== MCP tool call ===")
        print("None. Ask for a Zestimate on a street address so get_zestimate runs.\n")
    if listed and "get_zestimate" not in listed and not calls:
        print("get_zestimate was not imported. Check the MCP URL and try again.\n")

    print("=== Model answer ===")
    print(output_text(resp) or "(empty)")


if __name__ == "__main__":
    main()
