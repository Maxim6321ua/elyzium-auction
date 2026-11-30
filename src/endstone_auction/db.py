import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS lots (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    seller_xuid  TEXT NOT NULL,
    seller_name  TEXT NOT NULL,
    item_type    TEXT NOT NULL,
    item_json    TEXT NOT NULL,
    item_name    TEXT NOT NULL,
    amount       INTEGER NOT NULL,
    currency     TEXT NOT NULL,
    price        INTEGER NOT NULL,
    category     TEXT NOT NULL,
    created_at   INTEGER NOT NULL,
    expires_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS lots_seller ON lots(seller_xuid);
CREATE INDEX IF NOT EXISTS lots_category ON lots(category);
CREATE TABLE IF NOT EXISTS claims (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    xuid         TEXT NOT NULL,
    kind         TEXT NOT NULL,          -- item | money
    item_type    TEXT,
    item_json    TEXT,
    item_name    TEXT,
    amount       INTEGER NOT NULL DEFAULT 0,
    currency     TEXT,
    money        INTEGER NOT NULL DEFAULT 0,
    note         TEXT NOT NULL DEFAULT '',
    created_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS claims_xuid ON claims(xuid);
CREATE TABLE IF NOT EXISTS history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    lot_id       INTEGER NOT NULL,
    seller_xuid  TEXT NOT NULL,
    seller_name  TEXT NOT NULL,
    buyer_xuid   TEXT NOT NULL,
    buyer_name   TEXT NOT NULL,
    item_type    TEXT NOT NULL,
    item_name    TEXT NOT NULL,
    amount       INTEGER NOT NULL,
    currency     TEXT NOT NULL,
    price        INTEGER NOT NULL,
    fee          INTEGER NOT NULL,
    at           INTEGER NOT NULL
);
"""


@dataclass
class Lot:
    id: int
    seller_xuid: str
    seller_name: str
    item_type: str
    item_json: str
    item_name: str
    amount: int
    currency: str
    price: int
    category: str
    created_at: int
    expires_at: int


@dataclass
class Claim:
    id: int
    xuid: str
    kind: str
    item_type: str | None
    item_json: str | None
    item_name: str | None
    amount: int
    currency: str | None
    money: int
    note: str
    created_at: int


class Storage:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self) -> None:
        self.db.commit()
        self.db.close()

    # ---- lots ----

    def add_lot(self, **f) -> int:
        cursor = self.db.execute(
            "INSERT INTO lots(seller_xuid, seller_name, item_type, item_json, item_name, amount, currency, price,"
            " category, created_at, expires_at) VALUES (:seller_xuid, :seller_name, :item_type, :item_json,"
            " :item_name, :amount, :currency, :price, :category, :created_at, :expires_at)",
            f,
        )
        self.db.commit()
        return int(cursor.lastrowid)

    def lot(self, lot_id: int) -> Lot | None:
        row = self.db.execute("SELECT * FROM lots WHERE id = ?", (lot_id,)).fetchone()
        return Lot(**dict(row)) if row else None

    def take_lot(self, lot_id: int) -> Lot | None:
        """Removes the lot and returns it, or None if it is already gone (sold, withdrawn, expired)."""
        lot = self.lot(lot_id)
        if lot is None:
            return None
        cursor = self.db.execute("DELETE FROM lots WHERE id = ?", (lot_id,))
        self.db.commit()
        return lot if cursor.rowcount == 1 else None

    def lots(self, category: str | None = None, seller: str | None = None) -> list[Lot]:
        sql, args = "SELECT * FROM lots", []
        where = []
        if category:
            where.append("category = ?")
            args.append(category)
        if seller:
            where.append("seller_xuid = ?")
            args.append(seller)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY created_at DESC"
        return [Lot(**dict(row)) for row in self.db.execute(sql, args)]

    def counts(self) -> dict[str, int]:
        return {row[0]: row[1] for row in self.db.execute("SELECT category, COUNT(*) FROM lots GROUP BY category")}

    def seller_count(self, xuid: str) -> int:
        return int(self.db.execute("SELECT COUNT(*) FROM lots WHERE seller_xuid = ?", (xuid,)).fetchone()[0])

    def expired(self, now: int) -> list[Lot]:
        return [Lot(**dict(row)) for row in self.db.execute("SELECT * FROM lots WHERE expires_at <= ?", (now,))]

    # ---- claims ----

    def add_item_claim(self, xuid: str, item_type: str, item_json: str, item_name: str, amount: int, note: str) -> None:
        self.db.execute(
            "INSERT INTO claims(xuid, kind, item_type, item_json, item_name, amount, note, created_at)"
            " VALUES (?, 'item', ?, ?, ?, ?, ?, ?)",
            (xuid, item_type, item_json, item_name, amount, note, int(time.time())),
        )
        self.db.commit()

    def add_money_claim(self, xuid: str, currency: str, money: int, note: str) -> None:
        self.db.execute(
            "INSERT INTO claims(xuid, kind, currency, money, note, created_at) VALUES (?, 'money', ?, ?, ?, ?)",
            (xuid, currency, money, note, int(time.time())),
        )
        self.db.commit()

    def claims(self, xuid: str) -> list[Claim]:
        return [Claim(**dict(row)) for row in self.db.execute("SELECT * FROM claims WHERE xuid = ? ORDER BY id", (xuid,))]

    def claim_count(self, xuid: str) -> int:
        return int(self.db.execute("SELECT COUNT(*) FROM claims WHERE xuid = ?", (xuid,)).fetchone()[0])

    def drop_claim(self, claim_id: int) -> bool:
        cursor = self.db.execute("DELETE FROM claims WHERE id = ?", (claim_id,))
        self.db.commit()
        return cursor.rowcount == 1

    # ---- history ----

    def log_sale(self, lot: Lot, buyer_xuid: str, buyer_name: str, fee: int) -> None:
        self.db.execute(
            "INSERT INTO history(lot_id, seller_xuid, seller_name, buyer_xuid, buyer_name, item_type, item_name,"
            " amount, currency, price, fee, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (lot.id, lot.seller_xuid, lot.seller_name, buyer_xuid, buyer_name, lot.item_type, lot.item_name,
             lot.amount, lot.currency, lot.price, fee, int(time.time())),
        )
        self.db.commit()
