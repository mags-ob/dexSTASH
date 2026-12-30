---
type: process
status: verified
verified: 2026-12-30 74afc43
description: Photos go into a batch, the scanner reads them, a person reviews and adds them to My Stash
consumes: [../objects/scanning/scan-batches.md, ../objects/catalog-and-sources/find-catalog-cards.md, ../objects/collection/cards.md]
produces: [../objects/scanning/scans.md, ../objects/scanning/scan-matches.md, ../objects/collection/copies.md, ../objects/collection/copy-history.md, ../objects/arts-and-pictures/learned-pictures.md]
---

# Scan a batch

Scanning cards: photos into a batch, read by the scanner, reviewed, then added.

## Input → Movement → Output

Input: card photos sent from the Scan page into a batch. Movement: each photo is saved as a waiting scan, the scanner reads its text and guesses the card, Enhanced Search may look at the picture, and the person reviews, fixes and adds. Output: copies in My Stash (through `set_quantity`), history lines with source `scan`, learned pictures, and the photo deleted.

## Why this shape

Scans queue by `status` in their own table, not as jobs, so a batch of hundreds of photos is a few hundred rows the scanner takes one at a time, and the web app never reads a photo itself. The photo and what was read are deleted as soon as a scan is added, so the database doesn't fill with photos; a deleted scan keeps its photo for Put back until the batch is done (`app/scans.py:315`).

## Steps

1. `scans.add_photo` saves a smaller copy of the photo and inserts a `waiting` scan; a photo sent twice is refused by its client id (`app/scans.py:108`).
2. The scanner's tick sees a waiting scan and starts the reader (`app/scan_worker.py:79`); `Worker._run` marks it `reading` (`app/scans.py:1242`).
3. `read_scan` reads the text, tries each likely language, keeps the best guesses and sets `ready` or `nomatch` (`app/scans.py:1138`); Enhanced Search is asked when the guesses are unsure.
4. Matched scans' cards are kept priced through `scan_matches` (`app/routes/scans.py:1095`, `app/scans.py:1353`).
5. Add N to My Stash posts the checked lines to `scans.add_lines` (`app/routes/scans.py:978`).
6. For each line, `add_card` adds the copies through `inventory.set_quantity` with source `scan`, saves the learned picture and drops the photo (`app/scans.py:217`); copies go into the chosen binder, else a waiting chase pocket takes one (`app/scans.py:259`).

## If you change this

- **Hits:** [Scans](../objects/scanning/scans.md) (status values), [Scanner](../objects/scanning/scanner.md), [Copies](../objects/collection/copies.md), [Learned pictures](../objects/arts-and-pictures/learned-pictures.md), [Binder copies](../objects/binders/binder-copies.md). A new status needs the scanner's queries and the batch page's piles.
- **Does not hit:** [Jobs](../objects/jobs-and-startup/jobs.md): reading a scan is not a job; [Import batches](../objects/imports-trade-grid/import-batches.md).

## Surfaces

| Surface | Role |
|---|---|
| Scan and batch pages | send photos, review, Add |
| Scanner process | reads photos |
| Trades | a batch with `trade_with`, finished by `finish_trade` |

## See

- Objects: [Scan batches](../objects/scanning/scan-batches.md), [Find catalog cards](../objects/catalog-and-sources/find-catalog-cards.md), [Cards](../objects/collection/cards.md), [Scans](../objects/scanning/scans.md), [Scan matches](../objects/scanning/scan-matches.md), [Copies](../objects/collection/copies.md), [Copy history](../objects/collection/copy-history.md), [Learned pictures](../objects/arts-and-pictures/learned-pictures.md)
- Source: [app/scans.py](../../../app/scans.py)
- Spec: [scanning.md](../../specs/scanning.md)
