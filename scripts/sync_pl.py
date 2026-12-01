"""Copy the 'P&L Data' Google Sheet (tab: Main Data, gid=0) into pl/data/*.csv
for the P&L dashboard at /pl/.

Runs on GitHub Actions, on the same schedule/pattern as sync_sheet.py for the
RPC tracker. Tries the quick CSV export first (this sheet's Month column is
already plain text like "Sep-26", so there's no date-formatting reason to
need the slower Excel-export path RPC's sync_sheet.py uses), then gviz.
"""
import csv, io, json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

SHEET_ID = "1ekONhU3apPWrydYnMQmzBlc1Yh7UWbR1s7C8U-o0rj4"
TAB = "Main Data"
GID = "0"
OUT = os.path.join(os.path.dirname(__file__), "..", "pl", "data")
UA = {"User-Agent": "pl-dashboard-sync"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        return r.read().decode("utf-8")


def from_export():
    return get(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}")


def from_gviz():
    text = get(f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&headers=1&sheet="
               + urllib.parse.quote(TAB))
    if text.lstrip().startswith("<") or "google.visualization" in text[:200]:
        raise RuntimeError("sheet is not shared for viewing")
    return text


def main():
    os.makedirs(OUT, exist_ok=True)
    try:
        text, via = from_export(), "quick csv"
    except Exception as e:
        print(f"quick csv failed ({e}); trying gviz")
        text, via = from_gviz(), "gviz"

    head = ",".join(next(csv.reader(io.StringIO(text)), [])).lower()
    if "item name" not in head or "grand total" not in head:
        sys.exit(f"'{TAB}' has unexpected columns: {head[:200]}")

    path = os.path.join(OUT, "pl.csv")
    old = open(path, encoding="utf-8").read() if os.path.exists(path) else None
    changed = old != text
    if changed:
        open(path, "w", encoding="utf-8").write(text)
        print(f"updated P&L Data.csv ({text.count(chr(10))} lines, via {via})")

    if changed or not os.path.exists(os.path.join(OUT, "meta.json")):
        json.dump({"copiedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "via": via},
                  open(os.path.join(OUT, "meta.json"), "w"))
    print("changed" if changed else "no change")


if __name__ == "__main__":
    main()
