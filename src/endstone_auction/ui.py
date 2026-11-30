"""Auction forms. Button text is green (§2), subtitles gold (§6), back/close dark grey (§8).
All texts come from the Elyzium lang files in the player's language (tr / T, see i18n.py)."""

import json

from endstone import Player
from endstone.form import ActionForm, Dropdown, Label, ModalForm, TextInput

from . import rules
from .i18n import T, lang_of, tr
from .market import CURRENCIES, pid

PAGE = 20
ICON_BACK = "textures/items/arrow"


def _values(data: str) -> list:
    try:
        value = json.loads(data)
    except (TypeError, ValueError):
        return []
    return value if isinstance(value, list) else []


def _cat(player, key: str) -> str:
    return tr(player, f"ely.auction.cat.{key}")


def open_main(plugin, player: Player, notice: str = "") -> None:
    auction = plugin.auction
    storage = plugin.storage
    lang = lang_of(player)
    mine = storage.seller_count(pid(player))
    limit = auction.limit(player)
    box = storage.claim_count(pid(player))
    total = sum(storage.counts().values())
    lines = [notice] if notice else []
    lines.append(tr(player, "ely.auction.main.info", total, f"{plugin.commission}%", auction.money(*plugin.listing_fee, lang=lang),
                    plugin.lot_hours))
    form = ActionForm(title=T("ely.auction.ui.open_main.1"), content="\n".join(lines))
    form.add_button(T("ely.auction.ui.open_main.2"), icon="textures/items/emerald", on_click=lambda p: open_categories(plugin, p))
    form.add_button(T("ely.auction.ui.open_main.3"), icon="textures/items/gold_ingot", on_click=lambda p: open_sell(plugin, p))
    form.add_button(T("ely.auction.ui.open_main.4", mine, limit), icon="textures/items/paper", on_click=lambda p: open_mine(plugin, p))
    box_text = tr(player, "ely.auction.box.empty_short") if not box else tr(player, "ely.auction.box.take_short", box)
    form.add_button(T("ely.auction.ui.open_main.5", box_text), icon="textures/blocks/chest_front", on_click=lambda p: open_box(plugin, p))
    form.add_button(T("ely.auction.ui.open_main.6"), icon="textures/ui/cancel")
    player.send_form(form)


def open_categories(plugin, player: Player) -> None:
    counts = plugin.storage.counts()
    form = ActionForm(title=T("ely.auction.ui.open_categories.1"), content=T("ely.auction.ui.open_categories.2"))
    for key, _name, icon in rules.CATEGORIES:
        form.add_button(T("ely.auction.ui.open_categories.4", _cat(player, key), counts.get(key, 0)), icon=icon,
                        on_click=lambda p, k=key: open_lots(plugin, p, k, 0))
    form.add_button(T("ely.auction.ui.open_categories.3"), icon=ICON_BACK, on_click=lambda p: open_main(plugin, p))
    player.send_form(form)


def _lot_button(plugin, player, lot) -> str:
    lang = lang_of(player)
    return (f"§2{lot.amount}x {plugin.auction.lot_name(lot, lang)}\n"
            f"§6{plugin.auction.money(lot.currency, lot.price, lang=lang)} §8{lot.seller_name}")


def open_lots(plugin, player: Player, category: str, page: int) -> None:
    lots = plugin.storage.lots(category=category)
    pages = max(1, (len(lots) + PAGE - 1) // PAGE)
    page = max(0, min(page, pages - 1))
    chunk = lots[page * PAGE:(page + 1) * PAGE]
    content = tr(player, "ely.auction.lots.page", page + 1, pages) if lots else tr(player, "ely.auction.lots.empty")
    form = ActionForm(title=f"§l§6{_cat(player, category)}", content=content)
    for lot in chunk:
        form.add_button(_lot_button(plugin, player, lot), on_click=lambda p, i=lot.id: open_lot(plugin, p, i, category, page))
    if page + 1 < pages:
        form.add_button(T("ely.auction.ui.open_lots.1"), icon=ICON_BACK, on_click=lambda p: open_lots(plugin, p, category, page + 1))
    form.add_button(T("ely.auction.ui.open_categories.3"), icon=ICON_BACK,
                    on_click=lambda p: open_lots(plugin, p, category, page - 1) if page > 0 else open_categories(plugin, p))
    player.send_form(form)


def _lot_text(plugin, player, lot) -> str:
    auction = plugin.auction
    lang = lang_of(player)
    stack = auction.make_stack(lot.item_type, lot.item_json, lot.amount)
    lines = [f"§f{lot.amount}x {auction.lot_name(lot, lang)}"]
    enchants = auction.enchant_lines(stack, lang)
    if enchants:
        lines.append(tr(player, "ely.auction.enchants", ", ".join(enchants)))
    lines.append(tr(player, "ely.auction.lot.info", auction.money(lot.currency, lot.price, lang=lang), lot.seller_name,
                    auction.time_left(lot, player)))
    return "\n".join(lines)


def open_lot(plugin, player: Player, lot_id: int, category: str, page: int) -> None:
    lot = plugin.storage.lot(lot_id)
    if lot is None:
        open_lots(plugin, player, category, page)
        player.send_message(plugin.chat_prefix_for(player) + tr(player, "ely.auction.gone"))
        return
    lang = lang_of(player)
    form = ActionForm(title=T("ely.auction.ui.open_lot.1", lot.id), content=_lot_text(plugin, player, lot))
    if lot.seller_xuid != pid(player):
        form.add_button(T("ely.auction.ui.open_lot.2", plugin.auction.money(lot.currency, lot.price, lang=lang)), icon="textures/ui/confirm",
                        on_click=lambda p: open_main(plugin, p, plugin.auction.buy(p, lot_id)))
    else:
        form.add_button(T("ely.auction.ui.open_lot.3"), icon="textures/ui/cancel",
                        on_click=lambda p: open_main(plugin, p, plugin.auction.withdraw(p, lot_id)))
    form.add_button(T("ely.auction.ui.open_categories.3"), icon=ICON_BACK, on_click=lambda p: open_lots(plugin, p, category, page))
    player.send_form(form)


def open_sell(plugin, player: Player) -> None:
    auction = plugin.auction
    lang = lang_of(player)
    slot, from_menu = auction.sell_slot(player)
    snap = auction.snapshot(player.inventory.get_item(slot)) if slot <= 8 else None
    if snap is not None:
        snap["slot"] = slot
    elif slot > 8:
        open_main(plugin, player, tr(player, "ely.auction.no_slot_right"))
        return
    problem = auction.can_sell(player, snap)
    if problem:
        open_main(plugin, player, "§c" + problem)
        return
    stack = player.inventory.get_item(slot)
    info = [tr(player, "ely.auction.sell.item", snap["amount"], auction.item_name(stack, lang))]
    if from_menu:
        info.append(tr(player, "ely.auction.sell.from_menu"))
    enchants = auction.enchant_lines(stack, lang)
    if enchants:
        info.append(tr(player, "ely.auction.enchants", ", ".join(enchants)))
    info.append(tr(player, "ely.auction.sell.category", _cat(player, snap["category"])))
    info.append(tr(player, "ely.auction.sell.fees", auction.money(*plugin.listing_fee, lang=lang), f"{plugin.commission}%"))

    def submit(p: Player, data: str) -> None:
        values = _values(data)
        if len(values) < 3:
            return
        try:
            currency = CURRENCIES[int(values[1] or 0)]
        except (IndexError, ValueError, TypeError):
            currency = "iron"
        open_main(plugin, p, auction.list_item(p, snap, currency, values[2]))

    player.send_form(
        ModalForm(
            title=T("ely.auction.ui.open_sell.1"),
            controls=[
                Label("\n".join(info)),
                Dropdown(T("ely.auction.ui.open_sell.3"), [tr(player, f"ely.auction.currency.{c}") for c in CURRENCIES], 0),
                TextInput(T("ely.auction.ui.open_sell.4"), T("ely.auction.ui.open_sell.5")),
            ],
            submit_button=T("ely.auction.ui.open_sell.2"),
            on_submit=submit,
        )
    )


def open_mine(plugin, player: Player) -> None:
    lots = plugin.storage.lots(seller=pid(player))
    lang = lang_of(player)
    content = tr(player, "ely.auction.mine.count", len(lots), plugin.auction.limit(player)) if lots else tr(player, "ely.auction.mine.none")
    form = ActionForm(title=T("ely.auction.ui.open_mine.1"), content=content)
    for lot in lots:
        form.add_button(T("ely.auction.ui.open_mine.2", lot.amount, plugin.auction.lot_name(lot, lang),
                          plugin.auction.money(lot.currency, lot.price, lang=lang), plugin.auction.time_left(lot, player)),
                        on_click=lambda p, i=lot.id, c=lot.category: open_lot(plugin, p, i, c, 0))
    form.add_button(T("ely.auction.ui.open_categories.3"), icon=ICON_BACK, on_click=lambda p: open_main(plugin, p))
    player.send_form(form)


def open_box(plugin, player: Player) -> None:
    auction = plugin.auction
    lang = lang_of(player)
    claims = plugin.storage.claims(pid(player))
    lines = []
    for claim in claims[:15]:
        note = auction.note_text(player, claim.note)
        if claim.kind == "money":
            lines.append(f"§f{auction.money(claim.currency, claim.money, lang=lang)} §8({note})")
        else:
            lines.append(f"§f{claim.amount}x {auction.claim_name(claim, lang)} §8({note})")
    if len(claims) > 15:
        lines.append(tr(player, "ely.auction.box.more", len(claims) - 15))
    form = ActionForm(title=T("ely.auction.ui.open_box.1"), content="\n".join(lines) if lines else tr(player, "ely.auction.box.empty"))
    if claims:
        form.add_button(T("ely.auction.ui.open_box.2"), icon="textures/ui/confirm", on_click=lambda p: open_main(plugin, p, auction.claim_all(p)))
    form.add_button(T("ely.auction.ui.open_categories.3"), icon=ICON_BACK, on_click=lambda p: open_main(plugin, p))
    player.send_form(form)
