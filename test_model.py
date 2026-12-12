import unittest
from unittest.mock import patch
from model import DEFAULTS, allocate, compare, geojson, parameters, run


class FreightTests(unittest.TestCase):
    def test_feeder_only(self):
        base, case, transitions, delta = compare({**DEFAULTS, "project":"feeder","capacity":100})
        self.assertEqual(transitions["rail","dfc"],100)
        self.assertEqual(transitions["road","dfc"],0)
        self.assertEqual(base[1]["rail"],case[1]["rail"]+case[1]["dfc"])
        self.assertEqual(delta["truck_km"],0)

    def test_reference_parity(self):
        r = run({"project":"reference"})
        self.assertTrue(all(v == 0 for v in r["changes"].values()))
        self.assertIsNone(r["bcr"])

    def test_new_demand_and_conservation(self):
        base, case, transitions, _ = compare({**DEFAULTS, "growth":20})
        self.assertEqual(sum(t for (a,b),t in transitions.items() if a=="new"),600)
        self.assertEqual(sum(base[1].values()),3000)
        self.assertEqual(sum(case[1].values()),3600)

    def test_capacity_and_geojson(self):
        r = run({"capacity":0})
        self.assertEqual(r["loads"]["dfc"][1],0)
        self.assertEqual(sum(f["properties"]["tonnes"] for f in geojson(r)["features"]),3000)
        self.assertEqual(r,run({"capacity":0}))

    def test_oversize_fixture_rejected_before_assignment(self):
        with patch("model.MAX_CORRIDOR_COHORTS", 2999):
            with self.assertRaisesRegex(ValueError, "corridor limit"):
                allocate(DEFAULTS, 27)

    def test_validation(self):
        for raw in ({"project":"invalid"},{"growth":-1},{"carbon":float("nan")},{"capacity":False}):
            with self.assertRaises(ValueError):
                parameters(raw)
