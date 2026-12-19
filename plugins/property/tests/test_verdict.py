"""Deal-screener verdict script: behaviour the skills and cross-host tests rely on."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "deal-screener"
BASE = {
    "user_inputs": {"asking_price": 240000},
    "property_yield": {"gross_yield_pct": 5.8},
    "property_comps": {"median": 264500, "count": 93},
}


def verdict(raw):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(raw, f)
    out = subprocess.run(
        [sys.executable, "-I", "-B", str(SKILL / "scripts" / "compute_verdict.py"),
         "--input", f.name, "--criteria", str(SKILL / "assets" / "underwriting-criteria.json")],
        capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class Verdict(unittest.TestCase):
    def test_d4_with_rental_listings_is_buy(self):
        result = verdict({**BASE, "rightmove_search_rent": {"count": 25}})
        self.assertEqual(result["decision"], "BUY")

    def test_missing_rental_listings_is_unknown_not_zero(self):
        # property-shared gates Rightmove listings, so this key is often absent.
        result = verdict(BASE)
        self.assertEqual(result["decision"], "WATCH")
        rental = next(s for s in result["signals"] if s["signal"] == "Rental listing count")
        self.assertEqual(rental["result"], "UNKNOWN")
        self.assertNotIn("0 listings", " ".join(result["reasons"]))


if __name__ == "__main__":
    unittest.main()
