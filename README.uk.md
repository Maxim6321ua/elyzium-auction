# Аукціон — Elyzium

[English](README.md) · **Українська**

Аукціон гравців: фіксовані ціни, комісія, ліміт лотів за рангом і скринька для непроданого.

## Можливості
- Лоти за категоріями, показ зачарувань
- Плата за виставлення і комісія з продажу
- Непродане й куплене падає в скриньку

## Встановлення
1. Відкрийте **Releases** праворуч і завантажте **`endstone_auction-1.0.0-py3-none-any.whl`** з останнього релізу.
2. Скопіюйте файл `.whl` у папку `plugins/` вашого сервера [Endstone](https://github.com/EndstoneMC/endstone).
3. Перезапустіть сервер. У консолі має з’явитися `Enabling auction`.

**Вимоги:** Endstone 0.11 або новіший, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Інші плагіни Elyzium
- **elyzium-economy** — необов’язково, дає додаткові можливості
- **elyzium-ranks** — необов’язково, дає додаткові можливості

## Команди
| Команда | Що робить | Використання |
|---|---|---|
| `/ah` | Аукціон гравців (скорочення: /auction) | `/ah` |

## Дозволи
| Дозвіл | Що дає | За замовчуванням |
|---|---|---|
| `auction.use` | Купувати й продавати на аукціоні | усі |

Дозволи видаються будь-яким плагіном дозволів (на Elyzium — [elyzium-ranks](https://github.com/Maxim6321ua/elyzium-ranks), `/rank`).

## Налаштування
Стандартний конфіг — `src/endstone_auction/config.toml`; під час першого запуску він копіюється в `plugins/auction/config.toml` у папці сервера (правити там, потім перезапуск). Розділи/опції верхнього рівня: `lot_hours`, `commission_percent`, `listing_fee`, `max_price`, `limits`, `messages`.

## Мови
Усі тексти — ключі `ely.*`: гравець з українською мовою гри бачить українську, решта — англійську. Серверні тексти беруться з `lang.json`, вшитого у wheel. Форми й перекладні повідомлення чату перекладає клієнт, тож встановіть пак ресурсів **Elyzium Texts** з [elyzium-i18n](https://github.com/Maxim6321ua/elyzium-i18n) (без нього гравці бачитимуть сирі ключі на кшталт `ely.arena.title`).

## Примітки
Гроші — через elyzium-economy.

## Збірка з вихідників
```bash
pip install build
python -m build --wheel   # wheel з’явиться в dist/
```

---

## 💬 Спільнота

Бета-збірки, баг-репорти та голосування за нові функції:

[![Discord](https://discord.com/api/guilds/1461404933600444530/widget.png?style=banner2)](https://discord.gg/xTBa3JYG8n) [![Telegram](https://timoxacraft.com/live/telegram.png)](https://t.me/addonsmaxim)

[![YouTube](https://timoxacraft.com/live/youtube.png)](https://www.youtube.com/@TimoxaCraftStudio) [![TikTok](https://timoxacraft.com/live/tiktok.png)](https://www.tiktok.com/@timoxacraftstudio)

[![Website](https://timoxacraft.com/live/site.png)](https://timoxacraft.com)

Знайшли баг або маєте ідею? Напишіть нам — оновлення виходять завдяки вашим відгукам.

Створено **Timoxa Craft Studio (TCS)** · частина набору плагінів Elyzium Network.
