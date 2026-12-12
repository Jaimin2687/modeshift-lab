"""Evaluate a stated intervention against source-linked measured OD freight."""
import argparse
from collections import Counter
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
from urllib.parse import urlsplit


MODES = {"road", "rail", "dfc", "coastal", "inland"}
LIMIT = 2500
MAX_BYTES = 2_000_000
VERSION = "measured-od-v1"
# Hostnames verified against the challenge participant's Freight Transport Model catalogue.
CATALOGUE_HOSTS = {
    "digitwingrandchallenge.nldsl.in", "lgdirectory.gov.in", "ugi.pmgatishakti.gov.in",
    "morth.gov.in", "pmgsygeosadak.dord.gov.in", "data.gov.in", "dfccil.com",
    "icegate.gov.in", "nhlml.org", "sezindia.gov.in", "iwai.gov.in",
    "iwaicargoportal.nic.in", "ipa.org.in", "dpiit.gov.in", "dcmsme.gov.in",
    "shipmin.gov.in", "aai.gov.in", "tradestat.commerce.gov.in", "ldb.co.in",
    "goulip.in", "ihmcl.co.in", "gst.gov.in",
}


def text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise ValueError(f"Expected a nonempty text field for {label} (up to 500 characters)")
    return value.strip()


def number(value, label, positive=False):
    if type(value) not in (float, int) or not 0 <= value <= 1e15 or not math.isfinite(value) or positive and value == 0:
        raise ValueError(f"Invalid numeric value for {label}")
    return value


def records(bundle, name):
    rows = bundle.get(name)
    if not isinstance(rows, list) or not 1 <= len(rows) <= LIMIT:
        raise ValueError(f"{name} must contain between 1 and {LIMIT} records")
    indexed = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"Invalid record in {name}")
        key = text(row.get("id"), name + ".id")
        if key in indexed:
            raise ValueError(f"Duplicate {name} id {key}")
        indexed[key] = row
    return indexed


def referenced(row, field, lookup):
    key = text(row.get(field), field)
    if key not in lookup:
        raise ValueError(f"Unknown {field}: {key}")
    return key


def validate_sources(sources):
    for row in sources.values():
        url = urlsplit(text(row.get("url"), "source URL"))
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            raise ValueError("Source URL must be HTTPS without embedded credentials")
        host = url.hostname.lower().rstrip(".")
        if not any(host == allowed or host == "www." + allowed for allowed in CATALOGUE_HOSTS):
            raise ValueError(f"Source host is outside the reviewed Freight Transport Model catalogue: {host}")
        if url.port not in (None,443) or "\\" in url.netloc:
            raise ValueError("Unexpected source URL authority")
        date.fromisoformat(text(row.get("as_of"), "source date"))
        text(row.get("publisher"), "publisher")
        text(row.get("locator"), "source table, page, or record identifier")


def prepare_routes(routes, links, sources):
    for link in links.values():
        referenced(link, "source", sources)
        text(link.get("from"), "link origin")
        text(link.get("to"), "link destination")
        if link["from"] == link["to"] or text(link.get("mode"), "link mode") not in MODES:
            raise ValueError("Link requires distinct endpoints and a known mode")
        for field in ("km", "inr_per_tkm", "g_co2e_per_tkm", "capacity_tonnes"):
            number(link.get(field), field, positive=field == "km")
        if link["mode"] == "road":
            number(link.get("payload_tonnes"), "road payload", positive=True)
            empty = number(link.get("empty_km_fraction"), "empty-km fraction")
            if empty >= 1:
                raise ValueError("empty_km_fraction must be below 1")
    for route in routes.values():
        referenced(route, "source", sources)
        chain = route.get("links")
        if not isinstance(chain,list) or not 1 <= len(chain) <= 50:
            raise ValueError("Route needs 1–50 ordered links")
        if any(not isinstance(k,str) or k not in links for k in chain) or len(set(chain)) != len(chain):
            raise ValueError("Unknown or repeated route link")
        if any(links[a]["to"] != links[b]["from"] for a,b in zip(chain,chain[1:])):
            raise ValueError("Disconnected route")
        nodes = [links[chain[0]]["from"], *(links[k]["to"] for k in chain)]
        if len(set(nodes)) != len(nodes):
            raise ValueError("Route revisits a network node")
        if text(route.get("service"), "route service") not in {links[k]["mode"] for k in chain}:
            raise ValueError("Main service must occur in the route")
        number(route.get("handling_inr_per_tonne"), "handling charge")


def evaluate(bundle):
    if not isinstance(bundle,dict) or bundle.get("schema") != VERSION:
        raise ValueError("Expected measured-od-v1 input")
    start = date.fromisoformat(text(bundle.get("start"), "period start"))
    end = date.fromisoformat(text(bundle.get("end"), "period end"))
    if end < start:
        raise ValueError("Period end precedes start")
    sources, links, routes, demand = (records(bundle,name) for name in ("sources","links","routes","demand"))
    validate_sources(sources)
    prepare_routes(routes, links, sources)
    policy = bundle.get("policy")
    if not isinstance(policy,dict):
        raise ValueError("Missing intervention policy")
    text(policy.get("name"), "policy name")
    multipliers = policy.get("tariff_multipliers", {})
    capacities = policy.get("link_capacities_tonnes", {})
    for overrides, lookup in ((multipliers,MODES),(capacities,links)):
        if not isinstance(overrides,dict) or any(k not in lookup for k in overrides):
            raise ValueError("Unknown policy mode or link")
        for key, value in overrides.items():
            number(value, key)
    remaining = {k:capacities.get(k,v["capacity_tonnes"]) for k,v in links.items()}
    reference_load = Counter()
    metrics = [{k:0.0 for k in ("tonnes","tonne_km","truck_km","co2e_tonnes","charge_inr")} for _ in range(2)]
    transitions, assignments = Counter(), []
    factors = [{},{}]
    for phase in range(2):
        for route_id,r in routes.items():
            f = Counter(charge_inr=r["handling_inr_per_tonne"], tonnes=1)
            for link_id in r["links"]:
                link = links[link_id]
                km, mode = link["km"], link["mode"]
                f["tonne_km"] += km
                f["charge_inr"] += km * link["inr_per_tkm"] * (multipliers.get(mode,1) if phase else 1)
                f["co2e_tonnes"] += km * link["g_co2e_per_tkm"] / 1e6
                if mode == "road":
                    f["truck_km"] += km / (link["payload_tonnes"] * (1-link["empty_km_fraction"]))
            factors[phase][route_id] = f

    def accumulate(phase,route_id,tonnes):
        for k,v in factors[phase][route_id].items():
            metrics[phase][k] += v * tonnes

    for key,row in sorted(demand.items()):
        referenced(row,"source",sources)
        base = referenced(row,"baseline_route",routes)
        tonnes = number(row.get("tonnes"),"measured tonnes",positive=True)
        text(row.get("commodity"),"commodity")
        origin, destination = text(row.get("origin"),"origin"), text(row.get("destination"),"destination")
        choices = row.get("eligible_routes")
        if not isinstance(choices,list) or not 1 <= len(choices) <= 50 or any(not isinstance(r,str) or r not in routes for r in choices):
            raise ValueError("Eligible routes must list 1–50 known route IDs")
        if len(set(choices)) != len(choices):
            raise ValueError("Duplicate eligible route")
        for route_id in [base,*choices]:
            path = routes[route_id]["links"]
            if (links[path[0]]["from"],links[path[-1]]["to"]) != (origin,destination):
                raise ValueError(f"OD endpoints do not match route {route_id} for {key}")
        accumulate(0,base,tonnes)
        for link in routes[base]["links"]:
            reference_load[link] += tonnes
        pending = tonnes
        for route_id in sorted(choices,key=lambda r:(factors[1][r]["charge_inr"],r!=base,r)):
            path = routes[route_id]["links"]
            flow = min(pending, *(remaining[k] for k in path))
            if flow > 0:
                for link in path:
                    remaining[link] -= flow
                accumulate(1,route_id,flow)
                transitions[routes[base]["service"],routes[route_id]["service"]] += flow
                assignments.append({"demand":key,"from_route":base,"to_route":route_id,"tonnes":flow})
                pending -= flow
            if pending <= 0:
                break
        if pending > 0:
            transitions[routes[base]["service"],"unserved"] += pending
            assignments.append({"demand":key,"from_route":base,"to_route":None,"tonnes":pending})
    if any(v > links[k]["capacity_tonnes"] + 1e-7 for k,v in reference_load.items()):
        raise ValueError("Baseline demand exceeds declared link capacity for the reporting period")
    unserved = sum(a["tonnes"] for a in assignments if a["to_route"] is None)
    digest = sha256(json.dumps(bundle,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return {"kind": "modeled_intervention_on_submitted_measurements","schema":VERSION,
            "source_review":"Listed catalogue hosts and structural references checked. Measurement values require upstream record verification.",
            "input_sha256":digest,"start":start.isoformat(),"end":end.isoformat(),
            "policy":policy,"sources":sources,"baseline":metrics[0],"scenario":metrics[1],
            "unserved_tonnes":unserved,"change":None if unserved else {k:metrics[1][k]-v for k,v in metrics[0].items()},
            "transitions":[{"from":a,"to":b,"tonnes":v} for (a,b),v in transitions.items()],
            "assignments":assignments,"method":"Lowest invoiced transport charge among eligible paths, stable demand-ID order, shared residual link capacity. Modeled counterfactual; source provenance supplied by importer."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    args = parser.parse_args()
    if args.input.stat().st_size > MAX_BYTES:
        parser.error("Input exceeds 2 MB")
    try:
        print(json.dumps(evaluate(json.loads(args.input.read_bytes())),indent=2,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
