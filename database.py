"""Runs SQL safely. The database is opened in read-only mode."""
import sqlite3
import time

import pandas as pd

DB_PATH = "shop.db"
ALLOWED = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
           33}  # 33 = recursive query


class UnsafeQuery(Exception):
    pass


def connect():
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def get_schema():
    con = connect()
    rows = con.execute("SELECT sql FROM sqlite_master WHERE type='table'").fetchall()
    con.close()
    return "\n".join(r[0] for r in rows)


def run_query(sql):
    words = sql.strip().split()
    if not words or words[0].lower() not in ("select", "with"):
        raise UnsafeQuery("Only read (SELECT) queries are allowed.")

    con = connect()
    denied = []

    def authorize(action, *args):
        if action in ALLOWED:
            return sqlite3.SQLITE_OK
        denied.append(action)
        return sqlite3.SQLITE_DENY

    con.set_authorizer(authorize)
    start = time.time()
    con.set_progress_handler(lambda: time.time() - start > 5, 10000)  # 5 second limit
    try:
        cur = con.execute(sql)
        columns = [c[0] for c in cur.description]
        return pd.DataFrame(cur.fetchmany(1000), columns=columns)
    except sqlite3.DatabaseError:
        if denied:
            raise UnsafeQuery("This query tries to do something that is not allowed.")
        raise
    finally:
        con.close()
