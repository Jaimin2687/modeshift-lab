"""Worked arithmetic fixtures, never stored as observed data."""
import unittest

from unittest.mock import patch
from measured import CATALOGUE_HOSTS, evaluate


def worked_case():
    links = []
    for mode, km, rate, emission in [("road", 100, 3, 80), ("rail", 90, 4, 20)]:
        link = dict(id=mode, mode=mode, km=km, inr_per_tkm=rate, g_co2e_per_tkm=emission,
                    capacity_tonnes=1000, source="test", to="B")
        link["from"] = "A"
        if mode == "road":
            link.update(payload_tonnes=10, empty_km_fraction=.2)
        links.append(link)
    return dict(schema="measured-od-v1",start="2026-10-01",end="2026-10-31",
                sources=[dict(id="test",publisher="Arithmetic test",url="https://example.org/test",
                              locator="Synthetic unit test",as_of="2026-10-31")],
                links=links, routes=[dict(id=m,links=[m],service=m,handling_inr_per_tonne=0,source="test") for m in ("road","rail")],
                demand=[dict(id="test-cohort",origin="A",destination="B",commodity="test",tonnes=100,
                             baseline_route="road",eligible_routes=["road","rail"],source="test")],
                policy=dict(name="Test rail discount",tariff_multipliers={"rail":.5},link_capacities_tonnes={"rail":60}))


@patch("measured.CATALOGUE_HOSTS", CATALOGUE_HOSTS | {"example.org"})
class MeasuredTests(unittest.TestCase):
    def test_pricing_emissions_and_capacity(self):
        result = evaluate(worked_case())
        self.assertEqual(result["baseline"]["truck_km"],1250)
        self.assertEqual(result["scenario"]["truck_km"],500)
        self.assertEqual(result["baseline"]["charge_inr"],30000)
        self.assertEqual(result["scenario"]["charge_inr"],22800)
        self.assertAlmostEqual(result["scenario"]["co2e_tonnes"],.428)
        self.assertEqual(result["transitions"][0],{"from":"road","to":"rail","tonnes":60})
        self.assertEqual(result["change"]["tonne_km"],-600)
        self.assertEqual(result["sources"]["test"]["publisher"],"Arithmetic test")

    def test_capacity_and_fingerprint(self):
        case = worked_case()
        case["policy"]["link_capacities_tonnes"]["road"]=0
        result = evaluate(case)
        self.assertEqual(result["unserved_tonnes"],40)
        self.assertIsNone(result["change"])
        self.assertEqual(result["input_sha256"],evaluate(case)["input_sha256"])
        self.assertNotEqual(result["input_sha256"],evaluate(worked_case())["input_sha256"])

    def test_routes_are_simple_paths(self):
        for cyclic in (False, True):
            case = worked_case()
            if cyclic:
                case["links"][1].update({"from":"B","to":"A"})
                case["routes"][0]["links"] = ["road","rail"]
            else:
                case["routes"][0]["links"] = ["road","road"]
            with self.assertRaises(ValueError):
                evaluate(case)

    def test_bad_source_od_amount_and_reference_limit(self):
        for table,key,value in [("sources","url","file:///secrets"),("sources","url","https://ihmcl.co.in.unlisted.test/fake"),("links","source","absent"),
                                ("links","km",float("nan")),("demand","origin","X"),
                                ("links","capacity_tonnes",50),("links","payload_tonnes",False),
                                ("routes","links",["road","rail"])]:
            with self.subTest(table=table,key=key,value=value):
                case=worked_case()
                case[table][0][key]=value
                with self.assertRaises(ValueError):
                    evaluate(case)
