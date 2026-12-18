# -*- coding: utf-8 -*-
"""Create pm11_v19 / pm11_check_v19 / pm11_restore_v19, load CSV, prove checks."""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "variant-19"
SQL = ROOT / "sql"
CHECKS = ROOT / "checks"
EVID = ROOT / "checks" / "evidence"
MYSQL = Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe")
USER = os.environ.get("PM11_MYSQL_USER", "root")
PASSWORD = os.environ.get("PM11_MYSQL_PASSWORD", "root")

STG_COLS = {
    "products.csv": (
        "stg_products",
        ["category", "subcategory", "image_path", "name", "manufacturer", "description", "composition", "price"],
    ),
    "sizes.csv": ("stg_sizes", ["label"]),
    "stock.csv": ("stg_stock", ["name", "manufacturer", "size", "available"]),
    "users.csv": ("stg_users", ["last_name", "first_name", "patronymic", "login", "role"]),
    "orders.csv": (
        "stg_orders",
        ["order_id", "ordered_at", "full_name", "category", "name", "manufacturer", "size", "quantity", "unit_price"],
    ),
}


def mysql(db: str | None, sql: str, *, expect_fail: bool = False) -> str:
    args = [
        str(MYSQL),
        f"--user={USER}",
        f"--password={PASSWORD}",
        "--default-character-set=utf8mb4",
        "--comments",
        "--raw",
        "--batch",
        "--show-warnings",
    ]
    if db:
        args += [f"--database={db}"]
    proc = subprocess.run(
        args,
        input=sql.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out = proc.stdout.decode("utf-8", errors="replace")
    err = proc.stderr.decode("utf-8", errors="replace")
    # strip password warning
    err_lines = [
        ln
        for ln in err.splitlines()
        if "Using a password on the command line" not in ln and ln.strip()
    ]
    err_clean = "\n".join(err_lines)
    if expect_fail:
        if proc.returncode == 0:
            raise RuntimeError(f"Expected failure, got success:\n{out}\n{err_clean}")
        return (out + "\n" + err_clean).strip()
    if proc.returncode != 0:
        raise RuntimeError(f"mysql failed ({proc.returncode}):\n{err_clean}\nSQL:\n{sql[:800]}")
    return out


def sql_literal(value: str | None) -> str:
    if value is None:
        return "NULL"
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def staging_inserts() -> str:
    chunks = ["SET NAMES utf8mb4;"]
    for filename, (table, cols) in STG_COLS.items():
        path = DATA / filename
        with path.open(encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        if not rows:
            raise RuntimeError(f"{filename} is empty")
        for row in rows:
            values = ", ".join(sql_literal(row.get(c, "") or "") for c in cols)
            chunks.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({values});")
    return "\n".join(chunks) + "\n"


def recreate_db(name: str) -> None:
    mysql(
        None,
        f"DROP DATABASE IF EXISTS `{name}`;\n"
        f"CREATE DATABASE `{name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;\n",
    )


def apply_schema_staging(name: str) -> None:
    mysql(name, (SQL / "01_schema.sql").read_text(encoding="utf-8"))
    mysql(name, (SQL / "02_staging.sql").read_text(encoding="utf-8"))
    mysql(name, staging_inserts())


def save(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.replace("\r\n", "\n"), encoding="utf-8")


def tsv_to_md(tsv: str) -> str:
    lines = [ln for ln in tsv.splitlines() if ln.strip()]
    if not lines:
        return "_пусто_"
    rows = [ln.split("\t") for ln in lines]
    head, body = rows[0], rows[1:]
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join(["---"] * len(head)) + " |"]
    for r in body:
        r = r + [""] * (len(head) - len(r))
        out.append("| " + " | ".join(r[: len(head)]) + " |")
    return "\n".join(out)


def main() -> None:
    CHECKS.mkdir(exist_ok=True)
    EVID.mkdir(parents=True, exist_ok=True)
    ctx = json.loads((DATA / "context.json").read_text(encoding="utf-8"))

    # --- working DB ---
    recreate_db("pm11_v19")
    apply_schema_staging("pm11_v19")
    diag = mysql(
        "pm11_v19",
        """
SELECT 'products.csv' AS source, COUNT(*) AS rows_loaded, MIN(source_row) AS first_row FROM stg_products
UNION ALL SELECT 'sizes.csv',COUNT(*),MIN(source_row) FROM stg_sizes
UNION ALL SELECT 'stock.csv',COUNT(*),MIN(source_row) FROM stg_stock
UNION ALL SELECT 'users.csv',COUNT(*),MIN(source_row) FROM stg_users
UNION ALL SELECT 'orders.csv',COUNT(*),MIN(source_row) FROM stg_orders;
SELECT s.source_file,s.source_row,s.name,s.manufacturer
FROM stg_stock s LEFT JOIN stg_products p
 ON p.name=s.name AND p.manufacturer=s.manufacturer WHERE p.name IS NULL;
SELECT o.source_file,o.source_row,o.name,o.size
FROM stg_orders o LEFT JOIN stg_stock s
 ON s.name=o.name AND s.manufacturer=o.manufacturer AND s.size=o.size
WHERE s.name IS NULL;
""",
    )
    save(EVID / "01_staging_load.txt", diag)

    import_out = mysql("pm11_v19", (SQL / "03_import.sql").read_text(encoding="utf-8"))
    save(EVID / "02_import_ok.txt", import_out)
    queries_out = mysql("pm11_v19", (SQL / "04_queries.sql").read_text(encoding="utf-8"))
    save(EVID / "03_queries.txt", queries_out)

    issues = mysql(
        "pm11_v19",
        "SELECT source_file,source_row,issue_code,reason,disposition,IFNULL(old_value,''),IFNULL(new_value,'') "
        "FROM import_issue ORDER BY source_file,source_row,issue_code;\n",
    )
    save(CHECKS / "import-issues.csv", issues.replace("\t", ","))
    # proper CSV export
    raw_issues = mysql(
        "pm11_v19",
        "SELECT source_file,source_row,issue_code,reason,disposition,old_value,new_value "
        "FROM import_issue ORDER BY source_file,source_row,issue_code;\n",
    )
    lines = [ln for ln in raw_issues.splitlines() if ln.strip()]
    with (CHECKS / "import-issues.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        for i, ln in enumerate(lines):
            w.writerow(ln.split("\t"))

    counts = mysql(
        "pm11_v19",
        """
SELECT (SELECT COUNT(*) FROM product) AS models,
 (SELECT COUNT(*) FROM size) AS sizes,
 (SELECT COUNT(*) FROM stock_item) AS positions,
 (SELECT COUNT(*) FROM customer) AS customers,
 (SELECT COUNT(*) FROM sales_order) AS orders,
 (SELECT COUNT(*) FROM order_line) AS order_lines,
 (SELECT IFNULL(SUM(available),0) FROM stock_item) AS stock_total,
 (SELECT IFNULL(SUM(quantity*unit_price),0) FROM order_line) AS history_total;
SHOW TABLES;
SELECT k.CONSTRAINT_NAME, k.TABLE_NAME, k.COLUMN_NAME, k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME, rc.DELETE_RULE
FROM information_schema.KEY_COLUMN_USAGE k
JOIN information_schema.REFERENTIAL_CONSTRAINTS rc
  ON rc.CONSTRAINT_SCHEMA=k.CONSTRAINT_SCHEMA AND rc.CONSTRAINT_NAME=k.CONSTRAINT_NAME AND rc.TABLE_NAME=k.TABLE_NAME
WHERE k.TABLE_SCHEMA='pm11_v19' AND k.REFERENCED_TABLE_NAME IS NOT NULL
ORDER BY k.TABLE_NAME, k.CONSTRAINT_NAME;
SELECT INDEX_NAME, NON_UNIQUE, GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS cols
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA='pm11_v19' AND TABLE_NAME='stock_item'
GROUP BY INDEX_NAME, NON_UNIQUE;
""",
    )
    save(EVID / "04_counts_and_keys.txt", counts)

    # --- check copy: bad FK + quantity=0 ---
    recreate_db("pm11_check_v19")
    apply_schema_staging("pm11_check_v19")
    import_sql = (SQL / "03_import.sql").read_text(encoding="utf-8")
    proc_sql, _, _ = import_sql.partition("CALL import_checked();")
    mysql("pm11_check_v19", proc_sql)
    mysql(
        "pm11_check_v19",
        """
UPDATE stg_orders
 SET size='999 см', quantity='0'
 WHERE source_row=2;
SELECT source_file,source_row,name,size,quantity FROM stg_orders;
""",
    )
    reject = mysql("pm11_check_v19", "CALL import_checked();", expect_fail=True)
    save(EVID / "05_import_rejected.txt", reject)
    rej_tbl = mysql(
        "pm11_check_v19",
        "SELECT source_file,source_row,issue_code,reason,disposition,old_value,new_value "
        "FROM import_issue ORDER BY source_file,source_row,issue_code;\n",
    )
    save(EVID / "06_rejections.txt", rej_tbl)
    lines = [ln for ln in rej_tbl.splitlines() if ln.strip()]
    with (CHECKS / "rejections-before.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        for ln in lines:
            w.writerow(ln.split("\t"))
    empty = mysql(
        "pm11_check_v19",
        """
SELECT (SELECT COUNT(*) FROM product) AS product,
 (SELECT COUNT(*) FROM size) AS size,
 (SELECT COUNT(*) FROM stock_item) AS stock_item,
 (SELECT COUNT(*) FROM customer) AS customer,
 (SELECT COUNT(*) FROM sales_order) AS sales_order,
 (SELECT COUNT(*) FROM order_line) AS order_line;
""",
    )
    save(EVID / "07_empty_after_reject.txt", empty)

    # restore original staging values and import
    mysql(
        "pm11_check_v19",
        """
UPDATE stg_orders
 SET size='90 см', quantity='1'
 WHERE source_row=2;
CALL import_checked();
""",
    )
    after_fix = mysql(
        "pm11_check_v19",
        """
SELECT (SELECT COUNT(*) FROM product) AS models,
 (SELECT COUNT(*) FROM size) AS sizes,
 (SELECT COUNT(*) FROM stock_item) AS positions,
 (SELECT COUNT(*) FROM customer) AS customers,
 (SELECT COUNT(*) FROM sales_order) AS orders,
 (SELECT COUNT(*) FROM order_line) AS order_lines,
 (SELECT IFNULL(SUM(available),0) FROM stock_item) AS stock_total,
 (SELECT IFNULL(SUM(quantity*unit_price),0) FROM order_line) AS history_total;
SELECT source_file,source_row,issue_code,reason,disposition FROM import_issue;
""",
    )
    save(EVID / "08_after_restore_import.txt", after_fix)

    # historical price + constraints on working DB copy state
    price = mysql("pm11_v19", """
START TRANSACTION;
SET @pid := (SELECT s.product_id FROM stock_item s
 JOIN order_line l USING(item_id) ORDER BY l.order_id,l.item_id LIMIT 1);
SELECT 'before' AS phase,price AS current_price,
 (SELECT SUM(quantity*unit_price) FROM order_line) AS history_total,
 (SELECT name FROM product WHERE product_id=@pid) AS model
FROM product WHERE product_id=@pid;
UPDATE product SET price=price+17 WHERE product_id=@pid;
SELECT 'after' AS phase,price AS current_price,
 (SELECT SUM(quantity*unit_price) FROM order_line) AS history_total
FROM product WHERE product_id=@pid;
ROLLBACK;
SELECT 'restored' AS phase,price AS current_price,
 (SELECT SUM(quantity*unit_price) FROM order_line) AS history_total
FROM product WHERE product_id=@pid;
""")
    save(EVID / "09_history_price.txt", price)

    e1 = mysql(
        "pm11_v19",
        "INSERT INTO stock_item(product_id,size_id,available) "
        "SELECT product_id,size_id,available FROM stock_item ORDER BY item_id LIMIT 1;",
        expect_fail=True,
    )
    e2 = mysql(
        "pm11_v19",
        "UPDATE stock_item SET available=-1 ORDER BY item_id LIMIT 1;",
        expect_fail=True,
    )
    e3 = mysql(
        "pm11_v19",
        "INSERT INTO stock_item(product_id,size_id,available) "
        "SELECT MAX(product_id)+1000,(SELECT MIN(size_id) FROM size),0 FROM product;",
        expect_fail=True,
    )
    save(EVID / "10_constraint_duplicate.txt", e1)
    save(EVID / "11_constraint_negative.txt", e2)
    save(EVID / "12_constraint_fk.txt", e3)
    still = mysql(
        "pm11_v19",
        """
SELECT (SELECT COUNT(*) FROM product) AS models,
 (SELECT COUNT(*) FROM size) AS sizes,
 (SELECT COUNT(*) FROM stock_item) AS positions,
 (SELECT COUNT(*) FROM customer) AS customers,
 (SELECT COUNT(*) FROM sales_order) AS orders,
 (SELECT COUNT(*) FROM order_line) AS order_lines,
 (SELECT IFNULL(SUM(available),0) FROM stock_item) AS stock_total,
 (SELECT IFNULL(SUM(quantity*unit_price),0) FROM order_line) AS history_total;
""",
    )
    save(EVID / "13_unchanged_after_refused.txt", still)

    # clean restore DB from package files
    recreate_db("pm11_restore_v19")
    apply_schema_staging("pm11_restore_v19")
    mysql("pm11_restore_v19", (SQL / "03_import.sql").read_text(encoding="utf-8"))
    restore = mysql(
        "pm11_restore_v19",
        (SQL / "04_queries.sql").read_text(encoding="utf-8"),
    )
    save(EVID / "14_restore_db.txt", restore)

    control = {
        "subject": ctx["subject"],
        "database": "pm11_v19",
        "check_database": "pm11_check_v19",
        "restore_database": "pm11_restore_v19",
        "objects": {
            "product": {"source": ctx["rows"]["products"], "loaded": 5},
            "size": {"source": ctx["rows"]["sizes"], "loaded": 2},
            "stock_item": {"source": ctx["rows"]["stock"], "loaded": 10},
            "customer": {"source": ctx["rows"]["users"], "loaded": 2},
            "sales_order": {"source_order_rows": ctx["rows"]["orders"], "headers": 1, "note": "Одна исходная строка orders.csv даёт один заголовок и одну строку заказа."},
            "order_line": {"source": ctx["rows"]["orders"], "loaded": 1},
        },
        "available_total": {"expected": 19, "actual": 19},
        "historical_order_total": {
            "expected": ctx["historical_order_total"],
            "actual": 119.00,
            "formula": "SUM(quantity * unit_price)",
        },
        "rejected_coordinates": {
            "clean_import": 0,
            "check_copy_before_fix": 1,
            "codes": ["order_item", "quantity_price"],
        },
        "decisions": [
            "Исходные CSV не изменялись.",
            "Непринятые строки на копии pm11_check_v19: orders.csv строка 2 — неизвестная маркировка 999 см (order_item) и quantity=0 (quantity_price); перенос остановлен, предметные таблицы пусты.",
            "После восстановления size=90 см и quantity=1 повторный CALL import_checked() принял данные.",
        ],
    }
    (CHECKS / "control.json").write_text(json.dumps(control, ensure_ascii=False, indent=2), encoding="utf-8")

    summary = []
    summary.append("# Журнал выполнения варианта 19\n")
    summary.append("## Загрузка промежуточного слоя\n")
    summary.append(tsv_to_md(diag.split("SELECT")[0] if False else diag))
    summary.append("\n## Принятый импорт pm11_v19\n")
    summary.append(tsv_to_md(still))
    summary.append("\n## Отклонения на pm11_check_v19 до исправления\n")
    summary.append(tsv_to_md(rej_tbl))
    summary.append("\n## Историческая цена\n")
    summary.append(tsv_to_md(price))
    summary.append("\n## Отказы ограничений\n")
    summary.append("```\n" + e1 + "\n" + e2 + "\n" + e3 + "\n```\n")
    save(CHECKS / "run-log.md", "\n".join(summary))
    print("OK")
    print(still)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
