# SkellyPings — Agent Guidance

Follow the containing workspace's `AGENTS.md` for Git policy, code comments policy, and continuity/skills.

## Ownership

The lightweight telemetry client (`skellypings/`) and separately configured server (`server/`) are distinct Python projects with their own dependencies. Keep server dependencies out of the client package and preserve the existing event/privacy contract.

## Guardrails & entry points

- Overview & configuration: [README.md](README.md)
- Never mutate gCloud configuration/resources or send live telemetry without explicit authorization; use isolated tests with mocked network effects by default.
