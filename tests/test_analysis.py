"""Checks that the pipeline reproduces the headline numbers from a clean run."""
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(scope="session", autouse=True)
def run_pipeline():
    for script in ["generate_data.py", "run_analysis.py"]:
        subprocess.run([sys.executable, str(ROOT / "src" / script)], check=True, cwd=ROOT / "src")


def headline():
    return pd.read_csv(ROOT / "results" / "headline_numbers.csv", index_col=0)["value"].astype(float)


def test_funnel_only_shrinks():
    f = pd.read_csv(ROOT / "results" / "funnel.csv")
    assert f.practitioners.is_monotonic_decreasing
    assert f.set_index("stage").share_of_previous.idxmin() == "first_referral_60_days"


def test_pilot_is_smaller_than_the_old_comparison():
    h = headline()
    assert 0 < h["pilot_lift_low"] < h["pilot_lift"] < h["old_gap"]


def test_calling_by_gain_beats_the_other_rules():
    h = headline()
    assert h["gain_rule_extra_referrals"] > h["order_rule_extra_referrals"] > h["likely_rule_extra_referrals"]


def test_early_winback_works_best():
    h = headline()
    assert h["winback_early"] > 10 * h["winback_late"] / 2 > h["winback_none"]


def test_headline_numbers_reproduce():
    h = headline()
    assert int(h["practitioners"]) == 12_000
    assert round(h["fertility_per_100"]) == 894
    assert round(h["pilot_lift"] * 100, 1) == 5.0
    assert round(h["gain_rule_extra_referrals"]) == 2991
    assert round(h["order_rule_extra_referrals"]) == 1654
