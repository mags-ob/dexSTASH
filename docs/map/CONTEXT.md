# How to walk the map

Open [AGENTS.md](AGENTS.md), pick a cluster in [objects/](objects/CONTEXT.md), read its `_index.md`, then
open only the cards you need. Never read the whole `objects/` folder: the indexes exist so you don't.

## Universes

| Universe | Meaning |
|---|---|
| **live** | In force. Build and cite against these. |
| **leftover** | Still there, no longer the main path. Touch only if that path is in scope. |
| **ghost** | Named or filed, but not wired (a table nothing reads, a stub). Don't build against these. |
| **unchecked** | A stub nobody has checked yet. Its one-line description is a guess from the table name. |

## Status

`stub` (frontmatter and heading only), `verified` (with a date, a commit and citations), or `stale`
(the code changed since). A card is `verified` only after its claims were read against the code, not just after its cited lines were found. A claim with "only", "never" or "every" names its exceptions, or it isn't verified.

## Rules

- Cite `path:line`. If a comment and the code disagree, the code wins and the card says so.
- Don't copy behaviour into a card: link the spec or the code that owns it.
- "If you change this" is first-order only: **Hits** and **Does not hit** (the obvious wrong next noun).
- Each `_index.md` is written by `_tools/index.py`. Never edit one by hand.
