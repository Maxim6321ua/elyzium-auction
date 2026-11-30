# Auction — Elyzium

Player auction with fixed prices, commission, rank-based lot limits and a claim box.

> 🇺🇦 Аукціон гравців: лоти за фіксованою ціною, комісія, скринька для непроданого і виручки

Part of the **Elyzium Network** plugin set by Timoxa Craft Studio (Minecraft Bedrock, [Endstone](https://github.com/EndstoneMC/endstone)).

## Features
- Lots by category, enchantment display
- Listing fee and sale commission
- Unsold and bought items go to a claim box

## Install
1. Download `endstone_auction-1.0.0-py3-none-any.whl` from the latest **Release** of this repo.
2. Put the `.whl` file into the `plugins/` folder of your Endstone server.
3. Restart the server. The config appears in `plugins/auction/config.toml` (the plugin data folder) on first start.

Requirements: Endstone 0.11+, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Works with
- elyzium-economy (optional, extra features)
- elyzium-ranks (optional, extra features)

## Commands
- `/ah`

## Permissions
| Permission | Description | Default |
|---|---|---|
| `auction.use` | Купувати й продавати на аукціоні | True |

## Languages
Texts are lang keys `ely.*`: Ukrainian for players whose game is in Ukrainian, English for everyone else. Server-side texts come from the bundled `lang.json`; forms and chat texts sent as translatable keys need the **Elyzium Texts** resource pack (repo `elyzium-i18n`, or the `elyzium-leaderboards-pack` RP).
## Notes
Uses elyzium-economy for money.

## Build from source
```bash
pip install build
python -m build --wheel
```
The wheel is written to `dist/`.

---
Private repository of Timoxa Craft Studio. Version 1.0.0.
