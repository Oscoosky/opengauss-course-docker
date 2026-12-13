"""启动引导：建表 + 首次灌入种子数据。

容器化部署时「表结构随应用走」很常见：应用启动即幂等地把库带到可用状态，
不需要额外的 migrate 容器或手工执行 SQL。
"""

from __future__ import annotations

import logging
import pathlib

import db

log = logging.getLogger("app.bootstrap")
SQL_DIR = pathlib.Path(__file__).parent / "sql"


def _read(name: str) -> str:
    return (SQL_DIR / name).read_text(encoding="utf-8")


def init_database() -> None:
    db.run_script(_read("schema.sql"))
    log.info("表结构已就绪")

    # openGauss 对 CREATE INDEX IF NOT EXISTS 的支持随版本而异，失败不影响功能
    try:
        db.run_script(
            "CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments (course_id);"
        )
    except Exception as exc:  # noqa: BLE001
        log.warning("创建选课表索引失败（可忽略）：%s", exc)

    row = db.fetch_one("SELECT COUNT(*) AS n FROM students")
    if row and int(row["n"]) == 0:
        db.run_script(_read("seed.sql"))
        log.info("种子数据已导入")
    else:
        log.info("已有数据，跳过种子导入")
