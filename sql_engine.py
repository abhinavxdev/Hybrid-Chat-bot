import re
import sqlite3
import time
from pathlib import Path

import sqlglot
from sqlglot import exp

import config

TABLE_KEYWORDS = {
    "customers": r"customer|client|account|tier|vip|region|email|signed up|joined|enterprise",
    "products": r"product|sku|item|categor|price|msrp|warranty|weight|perishable|electronic|software",
    "orders": r"order|bought|purchas|revenue|spen[dt]|sales|sold|ship|deliver|promo|paid|cancel",
    "refunds": r"refund|return|restock|money back",
    "support_tickets": r"ticket|support|sla|response|priority|\bp[1-4]\b|breach|complain",
}

JOIN_PATHS = {
    "refunds": {"orders", "customers"},
    "orders": {"customers"},
    "support_tickets": {"customers"},
}

COLUMN_NOTES = {
    "acct_tier": "customer's account tier; refund windows and SLAs depend on it",
    "is_vip_flag": "1 = VIP. Not the same thing as acct_tier",
    "unit_msrp_cents": "list price in CENTS",
    "net_paid_cents": "amount actually paid in CENTS; 0 means comped, still a real order",
    "rfd_amt_cents": "refunded amount in CENTS, may be partial",
    "restock_fee_cents": "restocking fee in CENTS",
    "ship_weight_g": "grams, NULL for software",
    "delivered_dt": "NULL if not delivered",
    "promo_code": "NULL if none was used",
    "resolved_dt": "NULL while the refund is still open",
    "first_resp_ts": "NULL if nobody has replied yet",
    "closed_ts": "NULL while the ticket is open",
    "ord_id": "NULL on tickets that are not about an order",
}

FORBIDDEN = tuple(
    getattr(exp, name)
    for name in ("Insert", "Update", "Delete", "Drop", "Create", "Alter", "AlterTable",
                 "Command", "Pragma", "Attach", "Detach", "Transaction", "Merge", "TruncateTable")
    if hasattr(exp, name)
)

BLOCKED_FUNCTIONS = {"load_extension", "randomblob", "zeroblob", "readfile", "writefile"}


class UnsafeSQL(Exception):
    pass


def connect(db_path):
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def table_names(db_path):
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
        return [r[0] for r in rows]
    finally:
        conn.close()


def pruned_schema(db_path, question):
    existing = table_names(db_path)
    q = question.lower()
    picked = {t for t, pattern in TABLE_KEYWORDS.items() if t in existing and re.search(pattern, q)}
    for t in list(picked):
        picked |= JOIN_PATHS.get(t, set()) & set(existing)
    if not picked:
        picked = set(existing)

    conn = connect(db_path)
    try:
        blocks = []
        for table in sorted(picked):
            ddl = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()[0]
            notes = []
            for col in conn.execute(f'PRAGMA table_info("{table}")').fetchall():
                name = col[1]
                if name in COLUMN_NOTES:
                    notes.append(f"-- {name}: {COLUMN_NOTES[name]}")
                if re.search(r"tier|status|_stat|priority|reason|cat_grp|speed|topic|region", name):
                    values = conn.execute(
                        f'SELECT DISTINCT "{name}" FROM "{table}" LIMIT 12'
                    ).fetchall()
                    notes.append(f"-- {name} values: {[v[0] for v in values]}")
            blocks.append("\n".join([ddl + ";", *notes]))
        return "\n\n".join(blocks)
    finally:
        conn.close()


def validate(sql, allowed_tables):
    try:
        statements = [s for s in sqlglot.parse(sql, read="sqlite") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        raise UnsafeSQL(f"could not parse SQL: {e}") from e

    if len(statements) != 1:
        raise UnsafeSQL("exactly one statement is allowed")

    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
        raise UnsafeSQL("only SELECT / WITH queries are allowed")
    if any(isinstance(node, FORBIDDEN) for node in tree.walk()):
        raise UnsafeSQL("query contains a write or admin operation")

    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    allowed = {t.lower() for t in allowed_tables} | ctes
    for table in tree.find_all(exp.Table):
        if table.name.lower() not in allowed:
            raise UnsafeSQL(f"unknown or restricted table: {table.name}")

    if re.search(r"'now'|\bcurrent_(date|time|timestamp)\b", sql, re.IGNORECASE):
        raise UnsafeSQL(f"do not use the system clock; use '{config.REFERENCE_DATE}'")

    return sql.strip().rstrip(";").strip()


def _authorizer(action, arg1, arg2, db_name, source):
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, 33):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() not in BLOCKED_FUNCTIONS:
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute(db_path, sql, max_rows=config.MAX_ROWS, timeout_s=config.SQL_TIMEOUT_S):
    conn = connect(db_path)
    deadline = time.monotonic() + timeout_s
    conn.set_authorizer(_authorizer)
    conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    if hasattr(conn, "setlimit"):
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    try:
        cur = conn.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(max_rows + 1)
    finally:
        conn.close()
    return {
        "columns": columns,
        "rows": [list(r) for r in rows[:max_rows]],
        "truncated": len(rows) > max_rows,
    }


def as_records(result):
    records = []
    for row in result["rows"]:
        record = {}
        for col, value in zip(result["columns"], row):
            if col.lower().endswith("_cents") and isinstance(value, (int, float)):
                record[col[:-6] + "_usd"] = f"${value / 100:,.2f}"
            else:
                record[col] = value
        records.append(record)
    return records
