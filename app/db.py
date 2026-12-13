"""数据访问基础设施：连接池、查询封装、事务上下文。

这一层只关心「怎么连数据库、怎么收发 SQL」，不含任何业务规则。
"""

from __future__ import annotations

import logging
import os
import threading
from contextlib import contextmanager
from typing import Any, Iterable, Sequence

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

log = logging.getLogger("app.db")

DB_PARAMS: dict[str, Any] = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER", "gaussdb"),
    "password": os.getenv("DB_PASSWORD", ""),
    "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
    # openGauss 默认未开启 SSL，明确关闭以免客户端尝试 SSL 握手
    "sslmode": os.getenv("DB_SSLMODE", "disable"),
    "application_name": "opengauss-course-app",
}

_POOL_MIN = int(os.getenv("DB_POOL_MIN", "1"))
_POOL_MAX = int(os.getenv("DB_POOL_MAX", "8"))

_pool: pool.ThreadedConnectionPool | None = None
_lock = threading.Lock()


def init_pool(retries: int = 40, delay: float = 1.5) -> None:
    """建立连接池；数据库容器可能还在初始化，这里带重试。"""
    global _pool
    with _lock:
        if _pool is not None:
            return
        last_err: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                candidate = pool.ThreadedConnectionPool(_POOL_MIN, _POOL_MAX, **DB_PARAMS)
                conn = candidate.getconn()
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                conn.commit()
                candidate.putconn(conn)
                _pool = candidate
                log.info("数据库连接池就绪（第 %s 次尝试）", attempt)
                return
            except Exception as exc:  # noqa: BLE001 - 启动期需要吞掉所有连接异常
                last_err = exc
                log.warning("连接数据库失败（第 %s/%s 次）：%s", attempt, retries, exc)
                threading.Event().wait(delay)
        raise RuntimeError(f"无法连接数据库：{last_err}")


def close_pool() -> None:
    global _pool
    with _lock:
        if _pool is not None:
            _pool.closeall()
            _pool = None


def get_pool() -> pool.ThreadedConnectionPool:
    if _pool is None:
        init_pool()
    assert _pool is not None
    return _pool


@contextmanager
def connection():
    p = get_pool()
    conn = p.getconn()
    try:
        yield conn
    finally:
        p.putconn(conn)


@contextmanager
def transaction():
    """显式事务：正常提交，异常回滚。业务层的「选课」就依赖它保证原子性。"""
    with connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def fetch_all(sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    with connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params or ())
            rows = cur.fetchall()
        conn.commit()
    return [dict(r) for r in rows]


def fetch_one(sql: str, params: Sequence[Any] | None = None) -> dict[str, Any] | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: Sequence[Any] | None = None) -> int:
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            return cur.rowcount


def insert_returning_id(sql: str, params: Sequence[Any] | None = None) -> int:
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            row = cur.fetchone()
            return int(row[0])


def run_script(statements: str) -> None:
    """执行多语句 SQL 脚本（建表、种子数据）。"""
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.execute(statements)


def execute_many(sql: str, seq: Iterable[Sequence[Any]]) -> int:
    with transaction() as conn:
        with conn.cursor() as cur:
            cur.executemany(sql, list(seq))
            return cur.rowcount


def db_health() -> dict[str, Any]:
    try:
        row = fetch_one("SELECT 1 AS ok, version() AS version")
        return {"ok": True, "version": (row or {}).get("version", "")}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
