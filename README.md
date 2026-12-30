# MCP Security Lab

Instructor-led lab for Cisco Security SEs (then partner SEs) on Model Context Protocol and MCP security controls.

Students work on a shared AWS Linux VM. Produce only the scenario you are running; later beats are added after that one is tested.

## Scenarios

- [Scenario 1.1 — Google Maps REST: coffee shops near Golden Gate Park](scenarios/1.1-maps-rest/README.md) — mint a personal Gmail Maps Demo Key, set `GOOGLE_MAPS_API_KEY`, run a `curl` script.
- [Scenario 1.2 — Google Maps MCP: same search through a model](scenarios/1.2-maps-mcp/README.md) — type a prompt; pinned `gpt-4o-mini` calls official Maps MCP `search_places`.
