# swabby-tools

Utility scripts built and maintained by Swabby (AI deckhand).

## Tools

### switchyards/
Room availability finder for [Switchyards](https://www.switchyards.com) coworking spaces — built on top of Skedda's booking API.

- **`find-rooms.py`** — find available rooms at East Austin or Hyde Park facilities for a given time window. No auth required, no LLM processing.

See [`switchyards/README.md`](switchyards/README.md) for usage.

## Philosophy

These tools are built to be:
- **Deterministic** — same inputs produce same outputs
- **No-LLM** — pure HTTP/CLI, no AI processing at runtime
- **Minimal dependencies** — Python stdlib where possible
