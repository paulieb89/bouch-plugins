"""Block-screener rules: the eight acceptance fixtures plus the edge cases the skill relies on."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "block-screener"
FIXTURES = json.loads((SKILL / "evals" / "fixtures.json").read_text(encoding="utf-8"))
PROFILE = SKILL / "assets" / "criteria-profile.example.json"
STATUSES = {"matches provisional rule", "does not match", "unknown", "conflict", "not configured"}
DISPOSITIONS = {"candidate for review", "hold for evidence", "outside working target, review exception"}


def screen(data, profile=None):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "in.json"
        source.write_text(json.dumps(data), encoding="utf-8")
        criteria = PROFILE
        if profile is not None:
            criteria = Path(tmp) / "profile.json"
            criteria.write_text(json.dumps(profile), encoding="utf-8")
        out = subprocess.run(
            [sys.executable, "-I", "-B", str(SKILL / "scripts" / "screen_block.py"),
             "--input", str(source), "--criteria", str(criteria)],
            capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def statuses(result):
    return {row["criterion"]: row["status"] for row in result["criteria"]}


def case(case_id):
    return copy.deepcopy(next(c for c in FIXTURES["cases"] if c["id"] == case_id)["input"])


class Fixtures(unittest.TestCase):
    def test_eight_cases_meet_expectations(self):
        self.assertEqual([c["id"] for c in FIXTURES["cases"]], list("ABCDEFGH"))
        for c in FIXTURES["cases"]:
            with self.subTest(case=c["id"]):
                result = screen(c["input"])
                expect = c["expect"]
                self.assertEqual(result["disposition"], expect["disposition"])
                got = statuses(result)
                for criterion, status in expect.get("status", {}).items():
                    self.assertEqual(got[criterion], status, criterion)
                if "outstanding_first" in expect:
                    self.assertEqual(result["outstanding_evidence"][0]["criterion"], expect["outstanding_first"])
                if "inside_broader_range" in expect:
                    row = next(r for r in result["criteria"] if r["criterion"] == "unit_count")
                    self.assertEqual(row["inside_broader_range"], expect["inside_broader_range"])

    def test_vocabulary_is_fixed_and_there_is_no_score(self):
        for c in FIXTURES["cases"]:
            result = screen(c["input"])
            self.assertIn(result["disposition"], DISPOSITIONS)
            self.assertLessEqual(set(statuses(result).values()), STATUSES)
            text = json.dumps(result).lower()
            for banned in ('"score"', '"verdict"', '"recommendation"', "buy", "reject\""):
                self.assertNotIn(banned, text, f"{c['id']}: {banned}")

    def test_unverified_title_claim_is_always_outstanding(self):
        result = screen(case("A"))
        tenure = next(r for r in result["criteria"] if r["criterion"] == "tenure")
        self.assertFalse(tenure["verified"])
        self.assertEqual(result["outstanding_evidence"][0]["criterion"], "tenure")

    def test_unavailable_tools_are_reported_not_treated_as_no_record(self):
        result = screen(case("F"))
        self.assertEqual(result["tool_coverage"]["epc"]["status"], "unavailable")
        self.assertTrue(any("not the same as no record" in n for n in result["notes"]))

    def test_commercial_category_is_noted_never_a_rejection(self):
        result = screen(case("E"))
        self.assertTrue(any("never a reason to reject" in n for n in result["notes"]))
        self.assertNotIn("does not match", statuses(result).values())


class Rules(unittest.TestCase):
    def test_average_can_pass_while_units_fail(self):
        # Nine flats averaging 41.9 m² with two under 30 m²: the per-unit rule must catch it.
        data = case("A")
        values = [50, 47, 37, 35, 20, 26, 38, 44, 80]
        data["observations"]["unit_count"][0]["value"] = 9
        data["observations"]["unit_floor_areas_m2"] = [
            {"unit": f"Flat {i + 1}", "value": v, "evidence": "tool", "source": "EPC"} for i, v in enumerate(values)]
        result = screen(data)
        row = next(r for r in result["criteria"] if r["criterion"] == "unit_floor_area")
        self.assertEqual(row["status"], "does not match")
        self.assertEqual(row["units_below_minimum"], ["Flat 5", "Flat 6"])
        self.assertEqual(result["disposition"], "outside working target, review exception")

    def test_partial_unit_evidence_is_unknown(self):
        data = case("A")
        data["observations"]["unit_floor_areas_m2"] = data["observations"]["unit_floor_areas_m2"][:5]
        self.assertEqual(statuses(screen(data))["unit_floor_area"], "unknown")

    def test_sources_straddling_the_minimum_conflict(self):
        data = case("A")
        data["observations"]["unit_floor_areas_m2"].append(
            {"unit": "Flat 1", "value": 26, "evidence": "tool", "source": "EPC"})
        result = screen(data)
        self.assertEqual(statuses(result)["unit_floor_area"], "conflict")
        self.assertEqual(result["disposition"], "hold for evidence")

    def test_unit_count_conflict_and_out_of_broader_range(self):
        data = case("A")
        data["observations"]["unit_count"].append({"value": 9, "evidence": "tool", "source": "EPC addresses"})
        self.assertEqual(statuses(screen(data))["unit_count"], "conflict")
        data = case("A")
        data["observations"]["unit_count"][0]["value"] = 24
        row = next(r for r in screen(data)["criteria"] if r["criterion"] == "unit_count")
        self.assertEqual(row["status"], "does not match")
        self.assertFalse(row["inside_broader_range"])
        self.assertIn("not rejected", row["reason"])

    def test_freehold_without_single_title_is_unknown(self):
        data = case("A")
        data["observations"]["tenure"] = [
            {"value": "freehold_unspecified", "evidence": "supplied_claim", "source": "listing"},
            {"value": "unclear", "evidence": "tool", "source": "price paid: three freehold rows, one date"}]
        result = screen(data)
        self.assertEqual(statuses(result)["tenure"], "unknown")
        self.assertEqual(result["disposition"], "hold for evidence")

    def test_official_title_verifies_and_leasehold_is_an_exception(self):
        data = case("A")
        data["observations"]["tenure"].append(
            {"value": "single_freehold", "evidence": "official_title", "source": "title register (supplied)"})
        result = screen(data)
        self.assertTrue(next(r for r in result["criteria"] if r["criterion"] == "tenure")["verified"])
        self.assertNotIn("tenure", [o["criterion"] for o in result["outstanding_evidence"]])
        data = case("A")
        data["observations"]["tenure"] = [{"value": "leasehold", "evidence": "supplied_claim", "source": "listing"}]
        self.assertEqual(screen(data)["disposition"], "outside working target, review exception")

    def test_official_title_settles_a_disagreement_with_the_listing(self):
        data = case("D")
        data["observations"]["tenure"][1]["evidence"] = "official_title"
        result = screen(data)
        tenure = next(r for r in result["criteria"] if r["criterion"] == "tenure")
        self.assertEqual(tenure["status"], "does not match")
        self.assertEqual(result["disposition"], "outside working target, review exception")

    def test_claims_are_not_reported_as_evidence(self):
        result = screen(case("A"))
        self.assertEqual(result["rests_on_claims_only"], ["unit_count", "unit_floor_area", "tenure"])
        self.assertIn("agent's claims alone", result["disposition_reason"])
        area = next(r for r in result["criteria"] if r["criterion"] == "unit_floor_area")
        self.assertIn("Claimed only", area["reason"])
        self.assertEqual([o["criterion"] for o in result["outstanding_evidence"]],
                         ["tenure", "unit_floor_area", "unit_count"])

    def test_the_cause_of_a_hold_is_listed_first(self):
        result = screen(case("C"))
        self.assertEqual(result["outstanding_evidence"][0]["criterion"], "unit_floor_area")

    def test_malformed_values_are_errors_not_unknowns(self):
        bad = []
        data = case("A"); data["observations"]["unit_count"][0]["value"] = "8"; bad.append(data)
        data = case("A"); data["observations"]["tenure"][0]["value"] = "Freehold"; bad.append(data)
        data = case("A"); data["observations"]["tenure"][0]["evidence"] = "agent"; bad.append(data)
        data = case("A"); del data["observations"]["unit_floor_areas_m2"][0]["unit"]; bad.append(data)
        data = case("A"); data["tools"] = {"epc": "broken"}; bad.append(data)
        for data in bad:
            with self.assertRaises(subprocess.CalledProcessError) as ctx:
                screen(data)
            self.assertEqual(ctx.exception.returncode, 1)

    def test_bare_numbers_are_accepted_for_single_figures(self):
        data = case("C")
        data["observations"]["total_floor_area_m2"] = 280
        data["observations"]["asking_price"] = 600000
        result = screen(data)
        self.assertEqual(statuses(result)["unit_floor_area"], "unknown")
        self.assertIn("35.0 m²", next(r for r in result["criteria"] if r["criterion"] == "unit_floor_area")["reason"])

    def test_two_sources_for_one_flat_are_one_flat(self):
        data = case("A")
        for entry in list(data["observations"]["unit_floor_areas_m2"]):
            data["observations"]["unit_floor_areas_m2"].append({**entry, "evidence": "tool", "source": "EPC"})
        result = screen(data)
        area = next(r for r in result["criteria"] if r["criterion"] == "unit_floor_area")
        self.assertEqual(area["status"], "matches provisional rule")
        self.assertFalse(area["claim_only"])

    def test_more_areas_than_units_is_unknown(self):
        data = case("A")
        data["observations"]["unit_floor_areas_m2"].append(
            {"unit": "Flat 9", "value": 40, "evidence": "tool", "source": "EPC"})
        self.assertEqual(statuses(screen(data))["unit_floor_area"], "unknown")

    def test_not_run_tools_are_reported(self):
        data = case("A")
        data["tools"] = {"epc": {"status": "not_run", "note": "no postcode"}}
        self.assertTrue(any("not run" in n for n in screen(data)["notes"]))

    def test_configured_price_returns_and_area(self):
        profile = json.loads(PROFILE.read_text(encoding="utf-8"))
        profile["price"]["max_gbp"] = 1000000
        profile["returns"]["min_gross_yield_pct"] = 7.0
        profile["geography"]["postcode_areas"] = ["NG", "DE"]
        data = case("G")
        data["observations"]["annual_rent"] = {"value": 92000, "evidence": "supplied_claim", "source": "listing"}
        data["observations"]["location"] = {"postcode": "ng1 1aa"}
        got = statuses(screen(data, profile))
        self.assertEqual(got["price"], "does not match")
        self.assertEqual(got["returns"], "matches provisional rule")
        self.assertEqual(got["geography"], "matches provisional rule")

    def test_gross_yield_is_reported_without_a_hurdle(self):
        data = case("G")
        data["observations"]["asking_price"]["value"] = 900000
        data["observations"]["annual_rent"] = {"value": 72000, "evidence": "supplied_claim", "source": "listing"}
        row = next(r for r in screen(data)["criteria"] if r["criterion"] == "returns")
        self.assertEqual(row["status"], "not configured")
        self.assertEqual(row["gross_yield_pct_on_supplied_inputs"], 8.0)

    def test_bad_input_exits_non_zero(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json") as f:
            f.write("{not json")
            f.flush()
            run = subprocess.run([sys.executable, "-I", "-B", str(SKILL / "scripts" / "screen_block.py"),
                                  "--input", f.name, "--criteria", str(PROFILE)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 1)
            run = subprocess.run([sys.executable, "-I", "-B", str(SKILL / "scripts" / "screen_block.py"),
                                  "--input", f.name, "--criteria", f.name + ".missing"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)


if __name__ == "__main__":
    unittest.main()
