from pathlib import Path

from endstone import Player
from endstone.command import Command, CommandSender
from endstone.event import PlayerJoinEvent, event_handler
from endstone.plugin import Plugin

from . import ui
from .db import Storage
from .market import CURRENCIES, Auction, pid
from .i18n import T, lang_of, tr

__all__ = ["AuctionPlugin"]


def _int(raw, default: int, minimum: int = 0, maximum: int | None = None) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        value = default
    value = max(minimum, value)
    return min(maximum, value) if maximum is not None else value


class AuctionPlugin(Plugin):
    prefix = "Auction"
    api_version = "0.11"
    soft_depend = ["economy", "ranks"]

    commands = {
        "ah": {
            "description": "ely.cmd.ah",
            "usages": ["/ah"],
            "aliases": ["auction"],
            "permissions": ["auction.use"],
        }
    }

    permissions = {
        "auction.use": {"description": "Купувати й продавати на аукціоні", "default": True},
    }

    def on_enable(self) -> None:
        self.save_default_config()
        config = self.config or {}
        self.lot_hours = _int(config.get("lot_hours"), 48, 1, 24 * 30)
        self.commission = _int(config.get("commission_percent"), 10, 0, 90)
        fee = list(config.get("listing_fee") or ["iron", 1])
        fee_currency = str(fee[0]) if fee and str(fee[0]) in CURRENCIES else "iron"
        self.listing_fee = (fee_currency, _int(fee[1] if len(fee) > 1 else 1, 1, 0))
        self.max_price = _int(config.get("max_price"), 1_000_000, 1)
        self.limits = {str(k): _int(v, 3, 0, 500) for k, v in dict(config.get("limits") or {"default": 3}).items()}
        self.chat_prefix = str((config.get("messages") or {}).get("prefix") or "§8[§6Аукціон§8]§r ")
        self.storage = Storage(Path(self.data_folder) / "auction.db")
        self.auction = Auction(self)
        self.register_events(self)
        self.get_command("ah").executor = self
        self.server.scheduler.run_task(self, self.auction.expire, delay=200, period=1200)
        self.logger.info(f"Аукціон: лотів {sum(self.storage.counts().values())}, комісія {self.commission}%")
        try:
            self.logger.info(f"Самоперевірка предметів пройдена: {self.auction.self_test()}")
        except Exception as error:
            self.logger.error(f"Самоперевірка предметів НЕ пройдена: {error}. Продаж зачарованих речей може губити дані!")

    def chat_prefix_for(self, player) -> str:
        return self.chat_prefix if lang_of(player) == "uk" else "§8[§6Auction§8]§r "

    def on_disable(self) -> None:
        self.server.scheduler.cancel_tasks(self)
        storage = getattr(self, "storage", None)
        if storage is not None:
            storage.close()

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        if not isinstance(sender, Player):
            sender.send_message(T('ely.auction.__init__.on_command.1'))
            return True
        ui.open_main(self, sender)
        return True

    @event_handler
    def on_join(self, event: PlayerJoinEvent) -> None:
        player = event.player
        count = self.storage.claim_count(pid(player))
        if count:
            player.send_message(self.chat_prefix_for(player) + tr(player, "ely.auction.join_box", count))
