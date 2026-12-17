# Data fixes

Each file here corrects one mistake in downloaded card data. It's data, never code: it picks one type from a fixed
menu, names the sets or cards by id, and says why. Every install gets the fixes with each release, and installs
with "Get newer fixes from GitHub" on get a fix a day after it's merged here.

One file per fix, named for what it fixes in lower case with dashes (`keep-apart-sv09-117-sv2a-181.json`), and its
name added to `index.json`. The tests check every file (`tests/test_data_fixes.py`), so a pull request with a bad
file can't pass.

```json
{
  "format": 1,
  "type": "keep_arts_apart",
  "cards": ["sv09-117", "ja:SV2a-181"],
  "why": "Different pictures by the same artist."
}
```

| type | fields |
| --- | --- |
| `set_name` | `set`, `name` |
| `english_set_name` | `set`, `name` (the English name shown beside a Japanese or Chinese set) |
| `tcgplayer_set_match` | `set`, `group` (TCGplayer's group id, from TCGCSV) |
| `cardtrader_set_match` | `set`, `expansion` (CardTrader's expansion id, or `null` when CardTrader doesn't have it) |
| `keep_arts_apart` | `cards` (two or more card ids never joined as one art) |
| `join_arts` | `cards` (two or more card ids that are one art) |
| `card_number` | `card`, `number` (as printed) |

Anything someone set by hand on their install wins over a fix. Turning a fix off there puts back what the source had.
