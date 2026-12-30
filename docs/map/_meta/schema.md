# Map schema: card types and fields

File names are kebab-case slugs of the card's name (`price-quotes.md`).

## object (a noun)

| Field | Values |
|---|---|
| `type` | `object` |
| `cluster` | the folder under `objects/` it sits in |
| `universe` | `live`, `leftover`, `ghost`, or `unchecked` (stubs only) |
| `status` | `stub`, `verified`, `stale` |
| `description` | one line: what it holds |
| `entity` | the owning file, `path:line` where the table is created |
| `tables` | the tables the card covers, when it covers tables |
| `verified` | `<date> <commit>`, required when `status: verified` |

Body sections, in order: one sentence, Why this shape, Shape, Connected to, If you change this, Surfaces,
See. Template: [../_templates/object.md](../_templates/object.md).

## process (a verb)

`type: process`, `status`, `verified`, `description`, `consumes` and `produces` (links to object cards). Written only for movements
that really run. Template: [../_templates/process.md](../_templates/process.md).
