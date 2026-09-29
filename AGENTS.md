# Instructions for AI assistants

Before making project changes, read in this order:

1. `PROJECT_STATE.md`
2. `README.md`
3. `docs/DECISIONS.md`
4. relevant implementation files

`PROJECT_STATE.md` is the current source of truth for implementation status and next steps.

## Working rules

- Default to working on `main` unless the user explicitly requests a branch.
- Do not silently change established architecture.
- If an architectural decision changes, update `docs/DECISIONS.md`.
- If a new technical concept is introduced, explain it in `docs/02-know-how.md`.
- After every completed logical work unit, update:
  - `PROJECT_STATE.md`
  - `docs/PROJECT_LOG.md`
- Keep exact run and test commands current.
- Clearly distinguish:
  - implemented,
  - tested by an AI/tool environment,
  - verified by a human team member.
- Never commit secrets or real credentials.
- Keep the project simple enough for two students to understand and defend.
- Prefer readable code and explicit concepts over unnecessary abstraction.
