import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

root = Path(__file__).resolve().parent
source = root / "source.csv"
target = root / "result.csv"
fmt = "%Y-%m-%dT%H:%M:%S.%f"
utc = timezone.utc
utc_plus_six = timezone(timedelta(hours=6))
impure_multiplier = Decimal("0.75")
fields = []
rows = []

with source.open(newline="") as handle:
    reader = csv.DictReader(handle)
    fields = list(reader.fieldnames or [])
    for row in reader:
        rows.append(row)

product_a_prices = {}
processed = []

for row in rows:
    name = row["Name"].strip()
    purity = row["Purity"].strip().lower()
    dt = datetime.strptime(row["Datetime"].strip(), fmt).replace(tzinfo=utc)
    amount = Decimal(row["Amount"])
    price = Decimal(row["Price"])
    if purity == "impure":
        price *= impure_multiplier
    entry = dict(row)
    entry["Datetime"] = dt.astimezone(utc_plus_six).isoformat(timespec="milliseconds")
    entry["_dt"] = dt
    entry["_amount"] = amount
    entry["_price"] = price
    processed.append(entry)
    if name.lower() == "producta":
        product_a_prices[dt] = price

for entry in processed:
    name = entry["Name"].strip().lower()
    if name == "producta":
        total = entry["_price"] * entry["_amount"]
    else:
        reference = product_a_prices.get(entry["_dt"])
        if reference is None:
            raise ValueError(f"Missing Product A price for {entry['_dt'].isoformat()}")
        total = (entry["_price"] - reference) * entry["_amount"]
    entry["total"] = format(
        total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        "f",
    )
    del entry["_dt"]
    del entry["_amount"]
    del entry["_price"]

if "total" not in fields:
    fields.append("total")

with target.open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    for entry in processed:
        writer.writerow(entry)
