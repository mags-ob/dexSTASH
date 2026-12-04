<p align="center"><img src="app/static/icon-192.png" width="96" height="96" alt="dexSTASH logo"></p>

<h1 align="center">dexSTASH</h1>

<p align="center"><strong>Your Pokémon card collection, on your phone, on your own server.</strong><br>
Track set completion, find any card in any language, scan cards in batches and watch what your collection is worth.</p>

<p align="center">
<a href="https://github.com/mags-ob/dexSTASH/releases/latest"><img src="https://img.shields.io/github/v/release/mags-ob/dexSTASH?color=purple&label=version" alt="Latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/licence-AGPL--3.0-blue" alt="Licence: AGPL-3.0"></a>
<img src="https://img.shields.io/badge/docker-amd64%20%7C%20arm64-2496ED" alt="Docker: amd64 and arm64">
</p>

<p align="center">
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/home-dark.png"><img src="docs/screenshots/home-light.png" width="200" alt="Home: the collection's value, card count, most valuable card and recently added cards"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/set-dark.png"><img src="docs/screenshots/set-light.png" width="200" alt="A set page: 14 of 20 cards, sorted by value"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/card-dark.png"><img src="docs/screenshots/card-light.png" width="200" alt="A card page with its language and price"></picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/my-stash-dark.png"><img src="docs/screenshots/my-stash-light.png" width="200" alt="My Stash: every card you have"></picture>
</p>

<p align="center"><sub>Screenshots show the made-up demo set from <code>tools/demo_data.py</code>, not real card art.</sub></p>

## What it does

| Feature | What you get |
| --- | --- |
| **Sets** | How much of each set you have, with secret rares counted apart. |
| **Find** | Any card in every language TCGdex covers, plus mainland Chinese cards, by name or by describing the Pokémon. The same art in several languages shows once. |
| **Pokémon and artists** | A page for each Pokémon and artist, with cards grouped into arts: the same illustration in English, Japanese and Chinese. Follow one, and new cards come in with the nightly update. |
| **Scan** | Photograph cards in batches with your phone. Off until an admin turns it on. |
| **Trade** | Scan your cards and theirs, compare totals, and your stash updates when you finish. |
| **Prices** | TCGplayer, CardTrader and PriceCharting, averaged, with history and top movers. Updated nightly. |
| **Organise** | Binders you can share by link, chases (cards, a Pokémon or an artist), conditions, spending and pack pulls. |
| **Household** | Several logins sharing one collection, with who added what. |
| **Your data** | Import and export CSV (including Collectr format). Nightly backups, and a backup before every upgrade. |

## What you need

- A computer, NAS or small server with **Docker Compose** (amd64 or arm64).
- **Memory:** about 150 MB idle without scanning; up to 2 GB with scanning on.
- **A domain with HTTPS,** so phones can sign in and use the camera. The [setup guide](docs/deploy.md) covers a free DuckDNS name and the bundled Caddy.

## Quick start

```sh
mkdir dexstash && cd dexstash
curl -fsSLO https://raw.githubusercontent.com/mags-ob/dexSTASH/main/docker-compose.yml
curl -fsSL -o .env https://raw.githubusercontent.com/mags-ob/dexSTASH/main/.env.example
```

Then pick one:

<table>
<tr><th>You already run a reverse proxy in Docker</th><th>You don't</th></tr>
<tr><td valign="top">

In `.env`, set `DEXSTASH_NETWORK` to your proxy's Docker network and `DEXSTASH_NETWORK_EXTERNAL=true`. Point your domain at `dexstash:8000`.

```sh
docker compose up -d
```

</td><td valign="top">

Point your domain at your server and forward ports 80 and 443. Set `DEXSTASH_DOMAIN` in `.env`.

```sh
mkdir deploy && curl -fsSL -o deploy/Caddyfile \
  https://raw.githubusercontent.com/mags-ob/dexSTASH/main/deploy/Caddyfile
docker compose --profile caddy up -d
```

</td></tr>
</table>

Open your domain and enter the one-time setup code from `docker logs dexstash`. A short wizard does the rest.

> [!TIP]
> The **[full setup guide](docs/deploy.md)** covers every step, including HTTPS, scanning, backups and updating.

## Guides

| Guide | Covers |
| --- | --- |
| [Setup](docs/deploy.md) | Installing on your server, step by step |
| [Configuration](docs/configuration.md) | Every setting in `.env` and in the app |
| [Updating](docs/updating.md) | Getting a new version, and going back |
| [Backups](docs/backups.md) | Backing up and moving servers |
| [Scanning](docs/scanning.md) | The ways to run the scanner |
| [Data sources](docs/data-sources.md) | Where cards, pictures and prices come from |

## Where data comes from

Card data and prices download into your own `data/` folder while the app runs; none of it is in this repository.

- **Always on:** [TCGdex](https://tcgdex.dev) (sets, cards, pictures) and [PokéAPI](https://pokeapi.co) (Pokémon names, types, sprites).
- **On by default:** [TCGCSV](https://tcgcsv.com) (TCGplayer prices) and the [European Central Bank](https://www.ecb.europa.eu) (exchange rates).
- **Optional:** CardTrader and PriceCharting prices (your own API key), Limitless TCG pictures, mainland Chinese card datasets, Bulbapedia descriptions and the CLIP picture model for scanning. An admin turns these on in **Data sources**.

[NOTICE.md](NOTICE.md) credits each source and its terms.

## Development

FastAPI, Jinja and htmx on SQLite. No JavaScript build step.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements/requirements.lock pytest
python -m pytest -q                                # no network needed
DEXSTASH_HTTPS_ONLY=0 python tools/demo_data.py    # optional: demo data in an empty data folder (misty / pikachu123)
DEXSTASH_HTTPS_ONLY=0 uvicorn app.main:app --reload
```

To run your own build in Docker: clone the repo, `cp .env.example .env`, then `docker compose up -d --build`.

Start with [docs/architecture.md](docs/architecture.md) and the [specs](docs/specs/README.md). [CONTRIBUTING.md](.github/CONTRIBUTING.md) has the code style, [docs/lifecycle.md](docs/lifecycle.md) how a change becomes a release, and [AGENTS.md](AGENTS.md) the rules for AI coding assistants.

## Help

- **Questions and ideas:** [Discussions](https://github.com/mags-ob/dexSTASH/discussions)
- **Something broken:** [open an issue](https://github.com/mags-ob/dexSTASH/issues/new/choose)
- **Security problem:** report it privately as [SECURITY.md](.github/SECURITY.md) describes, not in an issue
- **What changed:** [CHANGELOG.md](CHANGELOG.md)

## Built with AI

dexSTASH is built with Anthropic's Claude. Claude writes most of the code, tests and docs, and the designer approves each plan before any code and each pull request before it merges. Nothing in the app is sent to an AI service: scanning runs on your own server.

## Licence

Free software under the [GNU AGPL v3.0](LICENSE): if you run a changed copy for other people, offer them your changes too. Card data, pictures, sprites, prices and models are under their own terms; see [NOTICE.md](NOTICE.md).

<sub>dexSTASH is a fan project, not affiliated with, endorsed by or sponsored by Nintendo, Creatures Inc., GAME FREAK inc. or The Pokémon Company.</sub>
