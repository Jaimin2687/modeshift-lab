"""Aggregate official monthly ETC crossing counts at their published grain."""
import csv
import hashlib
import io
import json
from pathlib import Path
from types import MappingProxyType

from tools.fetch_public_report import EXPECTED_SHA256, URL

REPORT = Path(__file__).parent / "data" / "ihmcl_bhubaneswar_2026_10.csv"
CLASSES = MappingProxyType({
    "car_jeep": "Car or jeep",
    "lcv": "Light commercial vehicle",
    "bus_truck": "Bus or two-axle truck",
    "three_axle": "Three axles",
    "four_to_six_axle": "Four to six axles",
    "osv": "Oversized vehicle",
})
REQUIRED_INPUTS = [
    {"field": "Commodity origin–destination demand", "unit": "tonnes / OD pair / commodity / day"},
    {"field": "Observed rail, road and water movements", "unit": "tonnes and tonne-km / mode / period"},
    {"field": "Vehicle payload and empty-running rate", "unit": "tonnes / loaded truck and % empty truck-km"},
    {"field": "Linked network, routes and terminal constraints", "unit": "km / link and tonnes / terminal / day"},
    {"field": "Observed tariffs, transit and handling", "unit": "₹ / tonne-km, hours / trip and ₹ / tonne"},
    {"field": "Mode-specific emissions and project cash flows", "unit": "g CO₂e / tonne-km and ₹ / year"},
]


def analyse(path=REPORT):
    raw = path.read_bytes()
    records = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if set(records.fieldnames or ()) != {"month", "plaza_and_piu", *CLASSES}:
        raise ValueError("Unexpected IHMCL snapshot columns")
    totals = {key: 0 for key in CLASSES}
    plazas = []
    seen = set()
    for record in records:
        name = record["plaza_and_piu"]
        if record["month"] != "2026-10" or not name or name in seen:
            raise ValueError("Invalid plaza-month identifier")
        seen.add(name)
        counts = {key: int(record[key]) for key in CLASSES}
        if any(count < 0 for count in counts.values()):
            raise ValueError("Transaction counts must be nonnegative")
        for key, count in counts.items():
            totals[key] += count
        plazas.append({"plaza": name, "classes": counts, "transactions": sum(counts.values())})
    if not plazas:
        raise ValueError("No observations in IHMCL snapshot")
    plazas.sort(key=lambda p: (-p["transactions"], p["plaza"]))
    ports = json.loads(REPORT.with_name("mopsw_east_coast_oct2026.json").read_text())
    return {
        "port_cargo": ports,
        "kind": "observed_traffic", "dataset": "IHMCL vehicle-class monthly ETC FASTag report",
        "period": "2026-10", "regional_office": "Bhubaneswar", "unit": "FASTag transactions per month",
        "source_url": URL, "source_sha256": EXPECTED_SHA256,
        "snapshot_sha256": hashlib.sha256(raw).hexdigest(), "classes": dict(CLASSES),
        "transactions": sum(totals.values()), "class_totals": totals, "plazas": plazas,
        "interpretation": "Counts cover ETC crossing events at reporting plazas. Repeated crossings and buses are included.",
        "forecast": {"available": False, "missing_inputs": REQUIRED_INPUTS},
    }
