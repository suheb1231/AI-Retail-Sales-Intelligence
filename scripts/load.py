"""Validate Superstore data by default. Use --apply only for an intended SQL upsert."""
import argparse
import csv
import os
import shutil
import subprocess
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "Superstore.csv"
SQL = ROOT / "database" / "load.sql"
FIELDS = ("Row ID", "Order ID", "Order Date", "Region", "Segment", "Category",
          "Sub-Category", "Sales", "Quantity", "Discount", "Profit")


def prepare(stage):
    try:
        SOURCE.read_bytes().decode("utf-8-sig")
        encoding = "utf-8-sig"
    except UnicodeDecodeError:
        encoding = "cp1252"
    seen, dates = set(), {}
    sales = profit = Decimal(0)
    with SOURCE.open(encoding=encoding, newline="") as src, stage.open(
        "x", encoding="utf-8", newline=""
    ) as out:
        reader = csv.DictReader(src, strict=True)
        missing = set(FIELDS) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing columns: {sorted(missing)}")
        writer = csv.writer(out)
        for row in reader:
            try:
                if None in row or any(not (row[k] or "").strip() for k in FIELDS):
                    raise ValueError("Malformed row or blank required field")
                rid, qty = int(row["Row ID"]), int(row["Quantity"])
                oid = row["Order ID"]
                date = datetime.strptime(row["Order Date"], "%d/%m/%y").date().isoformat()
                amount, discount, net = (Decimal(row[k]) for k in ("Sales", "Discount", "Profit"))
                if not all(v.is_finite() for v in (amount, discount, net)):
                    raise ValueError("Non-finite number")
                if amount < 0 or qty < 1 or not 0 <= discount <= 1:
                    raise ValueError("Invalid sales, quantity or discount")
                if rid in seen:
                    raise ValueError(f"Duplicate row ID {rid}")
                if dates.setdefault(oid, date) != date:
                    raise ValueError(f"Conflicting dates for {oid}")
                seen.add(rid)
                sales += amount
                profit += net
                writer.writerow([rid, oid, date, *(row[k] for k in FIELDS[3:7]),
                                 amount, qty, discount, net])
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
    if not seen:
        raise ValueError("Empty CSV")
    print(f"Rows: {len(seen):,} | Orders: {len(dates):,}")
    print(f"Sales: {sales:,.2f} | Profit: {profit:,.2f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", nargs="?", default=os.getenv("DB_NAME", "ai_sales_automation"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Validate files only (default)")
    mode.add_argument("--apply", action="store_true", help="Execute load.sql, including updates to matching row IDs")
    parser.add_argument("--psql", default=os.getenv("PSQL_PATH") or "psql", help="Path to psql executable")
    parser.add_argument("--host", default=os.getenv("DB_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "5433")))
    parser.add_argument("--user", default=os.getenv("DB_USER") or "postgres")
    args = parser.parse_args()
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    if not SQL.is_file():
        raise FileNotFoundError(SQL)
    if "stage.csv" not in SQL.read_text(encoding="utf-8-sig"):
        raise ValueError("Expected load.sql to reference stage.csv")
    with TemporaryDirectory(prefix="superstore-") as work:
        prepare(Path(work) / "stage.csv")
        if not args.apply:
            print("CHECK PASSED - no database connection or writes.")
            return
        exe = shutil.which(args.psql)
        if not exe and args.psql == "psql" and os.name == "nt":
            candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "PostgreSQL/18/bin/psql.exe"
            if candidate.is_file():
                exe = str(candidate)
        if not exe:
            raise FileNotFoundError("Set --psql to the full path of psql.")
        print(f"Applying SQL to {args.host}:{args.port}/{args.database} as {args.user}")
        subprocess.run([str(Path(exe).resolve()), "-X", "-W", "-v", "ON_ERROR_STOP=1",
                        "-h", args.host, "-p", str(args.port), "-U", args.user,
                        "-d", args.database, "-f", str(SQL)], cwd=work, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, csv.Error, subprocess.CalledProcessError) as error:
        sys.exit(f"ERROR: {error}")
