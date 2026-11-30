"""Auction rules: listing, buying, withdrawing, the claim box and expiry. All on the server thread."""

import json
import math
import re
import time

from endstone import Player
from endstone.inventory import ItemStack

from . import nbtcodec, rules
from .db import Lot
from .i18n import lang_of, tr

CURRENCIES = ("iron", "gold", "diamond")
CURRENCY_NAMES = {"iron": "Залізо", "gold": "Золото", "diamond": "Діаманти"}
CURRENCY_NAMES_EN = {"iron": "Iron", "gold": "Gold", "diamond": "Diamonds"}
ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V"}


def pid(player: Player) -> str:
    return player.xuid or str(player.unique_id)


def plain(text: str) -> str:
    return re.sub(r"§.", "", text or "")


class Auction:
    def __init__(self, plugin) -> None:
        self.plugin = plugin

    # ---- helpers ----

    @property
    def storage(self):
        return self.plugin.storage

    def economy(self):
        try:
            eco = self.plugin.server.plugin_manager.get_plugin("economy")
        except Exception:
            return None
        return eco if eco is not None and eco.is_enabled else None

    def money(self, currency: str, amount: int, lang: str = "uk") -> str:
        eco = self.economy()
        if eco is not None:
            try:
                return eco.fmt(currency, amount, lang)
            except TypeError:
                return eco.fmt(currency, amount)
            except Exception:
                pass
        names = CURRENCY_NAMES if lang == "uk" else CURRENCY_NAMES_EN
        return f"{amount} {names.get(currency, currency)}"

    def translate(self, key: str, lang: str = "uk") -> str:
        try:
            text = self.plugin.server.language.translate(key, None, "uk_UA" if lang == "uk" else "en_US")
            if text and text != key:
                return text
        except Exception:
            pass
        return ""

    def item_name(self, stack, lang: str = "uk") -> str:
        try:
            meta = stack.item_meta
            if meta.has_display_name and meta.display_name:
                return plain(meta.display_name)
        except Exception:
            pass
        for key in (getattr(stack, "translation_key", ""), getattr(stack.type, "translation_key", "")):
            if key:
                name = self.translate(key, lang)
                if name:
                    return name
        return rules.short(str(stack.type.id)).replace("_", " ").capitalize()

    def enchant_lines(self, stack, lang: str = "uk") -> list[str]:
        lines = []
        try:
            meta = stack.item_meta
            if not meta.has_enchants:
                return lines
            for enchant, level in meta.enchants.items():
                name = self.translate(enchant.translation_key, lang) or rules.short(str(enchant.id)).replace("_", " ")
                lines.append(f"{name} {ROMAN.get(level, level)}")
        except Exception:
            pass
        return lines

    def lore(self, stack) -> list[str]:
        try:
            meta = stack.item_meta
            return [str(line) for line in (meta.lore or [])] if meta.has_lore else []
        except Exception:
            return []

    def snapshot(self, stack) -> dict | None:
        """Everything needed to sell exactly this stack later and to check it did not change meanwhile."""
        if stack is None:
            return None
        item_type = str(stack.type.id)
        try:
            item_json = json.dumps(nbtcodec.encode(stack.nbt), ensure_ascii=False, sort_keys=True)
        except Exception:
            self.plugin.logger.exception("Не вдалося прочитати NBT предмета")
            return None
        enchanted = bool(self.enchant_lines(stack))
        return {
            "type": item_type,
            "json": item_json,
            "amount": int(stack.amount),
            "name": self.item_name(stack),
            "enchants": self.enchant_lines(stack),
            "category": rules.category(item_type, enchanted),
            "lore": self.lore(stack),
        }

    def lot_name(self, lot, lang: str) -> str:
        """The stored name is Ukrainian; other languages get the game's own name (cached per lot)."""
        if lang == "uk":
            return lot.item_name
        cache = self.__dict__.setdefault("_names", {})
        key = ("lot", lot.id, lang)
        if key not in cache:
            cache[key] = self.item_name(self.make_stack(lot.item_type, lot.item_json, lot.amount), lang)
        return cache[key]

    def claim_name(self, claim, lang: str) -> str:
        if lang == "uk" or not claim.item_type:
            return claim.item_name
        cache = self.__dict__.setdefault("_names", {})
        key = ("claim", claim.id, lang)
        if key not in cache:
            cache[key] = self.item_name(self.make_stack(claim.item_type, claim.item_json, claim.amount), lang)
        return cache[key]

    @staticmethod
    def note(key: str, *params) -> str:
        """Claim notes are stored as "@key|param|..." and shown in the reader's language."""
        return "@" + "|".join([key] + [str(p).replace("|", "/") for p in params])

    def note_text(self, player, note: str) -> str:
        if note.startswith("@ely."):
            key, *params = note[1:].split("|")
            return tr(player, key, *params)
        return note

    def make_stack(self, item_type: str, item_json: str, amount: int):
        stack = ItemStack(item_type, amount)
        try:
            stack.nbt = nbtcodec.decode(json.loads(item_json))
        except Exception:
            self.plugin.logger.exception("Не вдалося відновити NBT предмета")
        try:
            if stack.amount != amount:
                stack.amount = amount
        except Exception:
            pass
        return stack

    def limit(self, player: Player) -> int:
        limits = self.plugin.limits
        try:
            ranks = self.plugin.server.plugin_manager.get_plugin("ranks")
            user = ranks.storage.users.get(pid(player)) if ranks is not None and ranks.is_enabled else None
            if user is not None:
                group = ranks.ranks.group_of(user)
                return int(limits.get(group.id, limits.get("default", 3)))
        except Exception:
            pass
        return int(limits.get("default", 3))

    def notify(self, xuid: str, key: str, *params) -> bool:
        for player in self.plugin.server.online_players:
            if pid(player) == xuid:
                lang = lang_of(player)
                values = [p(lang) if callable(p) else p for p in params]
                player.send_message(self.plugin.chat_prefix_for(player) + tr(player, key, *values))
                return True
        return False

    def time_left(self, lot: Lot, player=None) -> str:
        left = max(0, lot.expires_at - int(time.time()))
        hours, minutes = left // 3600, left % 3600 // 60
        if player is None:
            return f"{hours} год {minutes} хв" if hours else f"{minutes} хв"
        return tr(player, "ely.auction.time.hm", hours, minutes) if hours else tr(player, "ely.auction.time.m", minutes)

    def self_test(self) -> str:
        """Enchanted item -> saved JSON -> item again: the enchantment and damage must survive."""
        stack = ItemStack("minecraft:diamond_sword", 1)
        meta = stack.item_meta
        meta.add_enchant("minecraft:sharpness", 4, True)
        stack.set_item_meta(meta)
        snap = self.snapshot(stack)
        back = self.make_stack(snap["type"], snap["json"], snap["amount"])
        level = back.item_meta.get_enchant_level("minecraft:sharpness")
        if str(back.type.id) != "minecraft:diamond_sword" or level != 4:
            raise RuntimeError(f"зачарування не збереглось: {back.type.id} sharpness={level}")
        return f"{snap['name']}, {', '.join(snap['enchants']) or 'без зачарувань'}"

    # ---- selling ----

    @staticmethod
    def is_menu_item(stack) -> bool:
        try:
            return str(stack.type.id).endswith(":main_menu")
        except Exception:
            return False

    def sell_slot(self, player: Player) -> tuple[int, bool]:
        """Slot whose item is sold: the one in hand, or - when the hand holds the menu item
        (the auction was opened from the menu) - the hotbar slot right of it. Returns (slot, from_menu)."""
        inventory = player.inventory
        slot = inventory.held_item_slot
        if self.is_menu_item(inventory.get_item(slot)):
            return slot + 1, True
        return slot, False

    def can_sell(self, player: Player, snap: dict | None) -> str | None:
        if snap is None:
            if self.sell_slot(player)[1]:
                return tr(player, "ely.auction.need_item_right")
            return tr(player, "ely.auction.need_item_hand")
        if snap.get("slot", 0) > 8:
            return tr(player, "ely.auction.no_slot_right_plain")
        reason = rules.forbidden_reason(snap["type"], snap["lore"])
        if reason:
            return tr(player, f"ely.auction.forbidden.{reason}")
        if self.storage.seller_count(pid(player)) >= self.limit(player):
            return tr(player, "ely.auction.limit_full", self.limit(player))
        return None

    def list_item(self, player: Player, snap: dict, currency: str, price_text: str) -> str:
        if currency not in CURRENCIES:
            return tr(player, "ely.auction.bad_currency")
        try:
            price = int(str(price_text).strip().replace(" ", ""))
        except ValueError:
            return tr(player, "ely.auction.bad_price")
        if price <= 0 or price > self.plugin.max_price:
            return tr(player, "ely.auction.price_range", self.plugin.max_price)
        problem = self.can_sell(player, snap)
        if problem:
            return "§c" + problem
        inventory = player.inventory
        slot = snap.get("slot", inventory.held_item_slot)
        current = self.snapshot(inventory.get_item(slot))
        if current is None or current["type"] != snap["type"] or current["amount"] != snap["amount"] or current["json"] != snap["json"]:
            return tr(player, "ely.auction.item_changed")
        eco = self.economy()
        if eco is None:
            return tr(player, "ely.auction.no_bank")
        fee_currency, fee = self.plugin.listing_fee
        if fee > 0 and not eco.debit(player, fee_currency, fee):
            return tr(player, "ely.auction.need_fee", self.money(fee_currency, fee, lang_of(player)))
        inventory.set_item(slot, None)
        now = int(time.time())
        lot_id = self.storage.add_lot(
            seller_xuid=pid(player), seller_name=player.name, item_type=snap["type"], item_json=snap["json"],
            item_name=snap["name"], amount=snap["amount"], currency=currency, price=price, category=snap["category"],
            created_at=now, expires_at=now + self.plugin.lot_hours * 3600,
        )
        self.plugin.logger.info(f"Лот #{lot_id}: {player.name} виставив {snap['amount']}x {snap['type']} за {price} {currency}")
        lang = lang_of(player)
        return tr(player, "ely.auction.listed", lot_id, snap["amount"], (snap["name"] if lang == "uk" else self.item_name(self.make_stack(snap["type"], snap["json"], snap["amount"]), lang)),
                  self.money(currency, price, lang))

    # ---- buying ----

    def buy(self, player: Player, lot_id: int) -> str:
        lot = self.storage.lot(lot_id)
        if lot is None:
            return tr(player, "ely.auction.gone_plain")
        if lot.seller_xuid == pid(player):
            return tr(player, "ely.auction.own_lot")
        eco = self.economy()
        if eco is None:
            return tr(player, "ely.auction.no_bank")
        if not eco.debit(player, lot.currency, lot.price):
            return tr(player, "ely.auction.no_money", self.money(lot.currency, lot.price, lang_of(player)))
        taken = self.storage.take_lot(lot_id)
        if taken is None:  # someone was faster: give the money back
            eco.credit(player, lot.currency, lot.price)
            return tr(player, "ely.auction.sniped")
        fee = math.ceil(lot.price * self.plugin.commission / 100)
        income = max(0, lot.price - fee)
        stack = self.make_stack(lot.item_type, lot.item_json, lot.amount)
        leftover = {}
        try:
            leftover = player.inventory.add_item(stack) or {}
        except Exception:
            self.plugin.logger.exception("Не вдалося видати куплений предмет")
            leftover = {0: stack}
        note = self.note("ely.auction.note.bought", lot.id)
        for rest in leftover.values():
            self.storage.add_item_claim(pid(player), lot.item_type, lot.item_json, lot.item_name, int(rest.amount), note)
        if income > 0:
            self.storage.add_money_claim(lot.seller_xuid, lot.currency, income,
                                         self.note("ely.auction.note.sold", f"{lot.amount}x {lot.item_name}", player.name))
        self.storage.log_sale(lot, pid(player), player.name, fee)
        self.notify(lot.seller_xuid, "ely.auction.market.buy.1", player.name, lot.amount,
                    lambda lg: self.lot_name(lot, lg), lambda lg: self.money(lot.currency, income, lg))
        self.plugin.logger.info(f"Лот #{lot.id} купив {player.name} за {lot.price} {lot.currency} (комісія {fee})")
        lang = lang_of(player)
        text = tr(player, "ely.auction.bought", lot.amount, self.lot_name(lot, lang), self.money(lot.currency, lot.price, lang))
        return text + (" " + tr(player, "ely.auction.bought_rest") if leftover else "")

    def withdraw(self, player: Player, lot_id: int) -> str:
        lot = self.storage.lot(lot_id)
        if lot is None or lot.seller_xuid != pid(player):
            return tr(player, "ely.auction.gone_plain")
        taken = self.storage.take_lot(lot_id)
        if taken is None:
            return tr(player, "ely.auction.gone_plain")
        self.storage.add_item_claim(lot.seller_xuid, lot.item_type, lot.item_json, lot.item_name, lot.amount,
                                    self.note("ely.auction.note.withdrawn"))
        return tr(player, "ely.auction.withdrawn", lot.amount, self.lot_name(lot, lang_of(player)))

    # ---- claim box ----

    def claim_all(self, player: Player) -> str:
        xuid = pid(player)
        claims = self.storage.claims(xuid)
        if not claims:
            return tr(player, "ely.auction.box.empty")
        eco = self.economy()
        got_items = got_money = 0
        left = 0
        for claim in claims:
            if claim.kind == "money":
                if eco is None:
                    left += 1
                    continue
                if eco.credit(player, claim.currency, claim.money) and self.storage.drop_claim(claim.id):
                    got_money += 1
                continue
            stack = self.make_stack(claim.item_type, claim.item_json, claim.amount)
            try:
                leftover = player.inventory.add_item(stack) or {}
            except Exception:
                self.plugin.logger.exception("Не вдалося видати предмет зі скриньки")
                left += 1
                continue
            self.storage.drop_claim(claim.id)
            got_items += 1
            for rest in leftover.values():
                self.storage.add_item_claim(xuid, claim.item_type, claim.item_json, claim.item_name, int(rest.amount), claim.note)
                left += 1
        if got_items or got_money:
            text = tr(player, "ely.auction.claimed", got_items, got_money)
        else:
            text = tr(player, "ely.auction.claimed_none")
        if left:
            text += " " + tr(player, "ely.auction.claimed_left")
        return text

    # ---- expiry ----

    def expire(self) -> None:
        for lot in self.storage.expired(int(time.time())):
            taken = self.storage.take_lot(lot.id)
            if taken is None:
                continue
            self.storage.add_item_claim(lot.seller_xuid, lot.item_type, lot.item_json, lot.item_name, lot.amount,
                                        self.note("ely.auction.note.expired"))
            self.notify(lot.seller_xuid, "ely.auction.market.expire.1", lot.amount, lambda lg: self.lot_name(lot, lg), self.plugin.lot_hours)
            self.plugin.logger.info(f"Лот #{lot.id} закінчився, повернуто продавцю {lot.seller_name}")
