# MCP Security Lab

Instructor-led lab for Cisco Security SEs (then partner SEs) on Model Context Protocol and MCP security controls.

Students work on a shared AWS Linux VM. Produce only the scenario you are running; later beats are added after that one is tested.

## Scenarios

- [Scenario 1.1 — Zillow MCP: Zestimate or ZIP for-sale count](1.1-zillow-mcp.md) — `python3 ask-zillow.py` from the repo root; type prompts at `MCP Prompt>` (Ctrl-C to quit). Pinned `gpt-4o-mini` calls official Zillow MCP `get_zestimate` or ZIP-wide `zillow_property_search` (`totalMatchingCount`). No Zillow account.
