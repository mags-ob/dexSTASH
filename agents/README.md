# agents/: one contract per phase, for whichever assistant is doing the work

Each file is tool-neutral: any assistant reads the contract for the issue's
current phase and acts as that agent. [AGENTS.md](../AGENTS.md) and
[rules/core.md](../rules/core.md) apply to all.

| Phase | Contract |
| --- | --- |
| Define | [definer](definer.md) |
| Build | [builder](builder.md) |
| Validate | [validator](validator.md), using the [reviewer](reviewer.md) passes |
| Done (release) | [releaser](releaser.md) |
| `process` issues | [process-editor](process-editor.md) |

## Contract shape

Goal, **Inputs** (exact paths, working and reference: read only these),
Process, **Outputs** (the only places it writes), **Check** (how the phase is
known to be done), Stop and ask, Hand-off. Keep each one short; a rule that
applies to more than one phase lives in [rules/](../rules/README.md) and is
linked, not copied.
