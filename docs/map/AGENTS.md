# dexSTASH map: front page

A map of what dexSTASH's code is made of and what a change would touch. It cites the code and links the
specs; the code is the source of truth, and the specs in [docs/specs/](../specs/README.md) say what each
part should do.

## Where things live

| Folder | What it holds |
|---|---|
| [objects/](objects/CONTEXT.md) | one card per noun (a table, or a module that owns one), in clusters |
| `processes/` | not written yet: the movements that really run (slice 3) |
| `effects/` | not written yet: "if you change X, open these cards" (slice 4) |
| [_meta/schema.md](_meta/schema.md) | the card types, fields and allowed values |
| `_templates/`, `_tools/` | blank cards, and `index.py`, which writes each cluster's `_index.md` |

## Route by question

| If you want to | Open |
|---|---|
| know what a thing is | the cluster's `_index.md` in [objects/](objects/CONTEXT.md), then one card |
| know how to read the map | [CONTEXT.md](CONTEXT.md) |
| add or fill a card | copy from `_templates/`, then run `python docs/map/_tools/index.py docs/map/objects/<cluster>` |

## Product names and code names

| In the app | In the code |
|---|---|
| My Stash, a copy | `inventory` |
| A printing | a row in `cards` |
| Chases | `wants` (links saved on a chase: `chase_links`) |
| A shared binder link | `binder_codes` |
| Find's catalog | `index_sets`, `index_cards` in the catalog database |
| A login | `users` |
| Catalog database | `dexstash-catalog.db`, attached as `catalog` (`app/catalog.sql`) |
