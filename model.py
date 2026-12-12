"""Deterministic freight allocation on an illustrative East Coast route set."""
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "data/corridor.json").read_text())
DEFAULTS = dict(project="terminal", tariff=0, carbon=0, coastal=0, growth=0, ev=0, toll=0, capacity=1600)
BOUNDS = dict(tariff=(-40, 40), carbon=(0, 6000), coastal=(0, 40), growth=(0, 40), ev=(0, 100), toll=(0, 3), capacity=(0, 5000))
MODES = ["road", "rail", "dfc", "coastal", "inland"]


def parameters(raw):
    if not isinstance(raw, dict) or set(raw) - DEFAULTS.keys():
        raise ValueError("Unknown scenario parameter")
    p = {**DEFAULTS, **raw}
    if p["project"] not in ("reference", "feeder", "terminal"):
        raise ValueError("Unknown project")
    for key, (low, high) in BOUNDS.items():
        if type(p[key]) not in (int, float) or not low <= p[key] <= high:
            raise ValueError(f"{key} must be between {low} and {high}")
    return p


def alternatives(od, p):
    options = {}
    road_grams = DATA["modes"]["road"]["grams"] * (1 - .55 * p["ev"] / 100)
    for mode, m in DATA["modes"].items():
        # Inland service is a hypothetical linked route for the first OD only.
        if mode == "inland" and od["commodity"] != "Coal":
            continue
        access = m["access"]
        handling = m["handling"]
        if p["project"] == "terminal" and mode == "rail":
            access, handling = 12, 185
        trunk = od["distance"] * m["distance_factor"]
        road_km = trunk if mode == "road" else access
        kg = (road_km * road_grams + (0 if mode == "road" else trunk * m["grams"])) / 1000
        tariff = m["rate"]
        if mode == "rail":
            tariff *= 1 + p["tariff"] / 100
        if mode == "coastal":
            tariff *= 1 - p["coastal"] / 100
        cost = trunk * tariff + access * 3.78 + handling + road_km * p["toll"]
        # Retain resource costs before tariff/toll transfers for appraisal.
        resource = trunk * m["rate"] + access * 3.78 + handling
        hours = trunk / m["speed"] + access / 40 + m["delay"]
        utility_cost = cost + hours * od["value_time"] + kg * p["carbon"] / 1000
        options[mode] = (utility_cost, cost, kg, road_km / (20 * .8), trunk, access, resource)
    return options


# Common one-tonne cohorts allow exact cross-scenario attribution in the prototype.
MAX_CORRIDOR_COHORTS = 25_000


def allocate(p, seed):
    cohort_counts = [round(od["tonnes"] * (1 + p["growth"] / 100)) for od in DATA["demand"]]
    if min(cohort_counts, default=0) < 0 or sum(cohort_counts) > MAX_CORRIDOR_COHORTS:
        raise ValueError(f"Scenario demand must fit the {MAX_CORRIDOR_COHORTS:,}-tonne corridor limit")
    totals = Counter()
    loads = Counter()
    tkm = Counter()
    assignments = {}
    remaining = p["capacity"]
    for i, od in enumerate(DATA["demand"]):
        options = alternatives(od, p)
        rng = random.Random(seed * 1000 + i)
        for cohort in range(cohort_counts[i]):
            # Persistent OD-specific common draws couple scenarios shipment by shipment.
            scores = {m: values[0] + 580 * math.log(-math.log(max(1e-15, rng.random())))
                      for m, values in options.items()}
            mode = min(scores, key=scores.get)
            if mode == "rail" and p["project"] != "reference" and remaining >= 1:
                path = "dfc"
                remaining -= 1
            else:
                path = mode
            assignments[(i, cohort)] = path
            _, cost, kg, trucks, trunk, access, resource = options[mode]
            loads[path] += 1
            tkm[path] += trunk
            tkm["road"] += access
            totals.update(cost=cost, co2=kg / 1000, truck_km=trucks, resource=resource)
    return totals, loads, tkm, assignments


def compare(p, seed=27):
    base = allocate({**DEFAULTS, "project":"reference"}, seed)
    case = allocate(p, seed)
    transitions = Counter((base[3].get(k, "new"), v) for k, v in case[3].items())
    changes = {k: base[0][k] - case[0][k] for k in base[0]}
    return base, case, transitions, changes


def run(raw):
    p = parameters(raw)
    base, case, transitions, changes = compare(p)
    intervals = sorted(compare(p, seed)[3]["co2"] for seed in range(8))
    capex = {"reference":0,"feeder":20000000,"terminal":75000000}[p["project"]]
    annuity = sum(1 / 1.08 ** t for t in range(1, 16))
    bcr = changes["resource"] * 300 * annuity / (capex * (1 + .025 * annuity)) if capex and not p["growth"] else None
    return dict(version=DATA["version"], run_id=hashlib.sha256(json.dumps([1, DATA, p], sort_keys=True).encode()).hexdigest()[:12],
                inputs=p, baseline=base[0], scenario=case[0], changes=changes, bcr=bcr,
                loads={m:[base[1][m], case[1][m]] for m in MODES},
                tonne_km={m:[base[2][m], case[2][m]] for m in MODES},
                transitions=[dict(origin=a, destination=b, tonnes=t) for (a,b),t in sorted(transitions.items())],
                co2_range=[intervals[0], intervals[-1]], provenance=DATA["provenance"])


def geojson(result):
    features = []
    nodes = DATA["nodes"]
    by_od = [Counter() for _ in DATA["demand"]]
    for (origin_id, _), mode in allocate(result["inputs"], 27)[3].items():
        by_od[origin_id][mode] += 1
    for i, od in enumerate(DATA["demand"]):
        counts = by_od[i]
        for mode, tonnes in counts.items():
            stops = [od["origin"], od["destination"]]
            if mode in ("coastal","inland"):
                stops.insert(1, od["port"])
            features.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=[nodes[n] for n in stops]),
                                 properties=dict(mode=mode, tonnes=tonnes, commodity=od["commodity"], schematic=True)))
    return dict(type="FeatureCollection", features=features, model=result)
