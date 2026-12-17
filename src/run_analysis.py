"""Runs every query in sql/, the pilot estimates, the call-priority comparison, the lead score test and next quarter's plan.
Writes results/*.csv. Every number in the README comes from these files."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

import generate_data as g

ROOT = Path(__file__).resolve().parents[1]
SQL, RES = ROOT / "sql", ROOT / "results"
SEED = 7
VALUE_PER_REFERRAL = 240      # assumed first-year net revenue from one referred patient (kit plus refills)
CALL_SHARE = 0.5              # the three reps can call about half of delivered samples each quarter


def query(con, name):
    return con.execute((SQL / name).read_text()).df()


def pilot_lifts(pilot_rows, rng, n_boot=2000):
    """Call minus email-only first-referral rate by type, with 95% bootstrap intervals."""
    out = []
    for t, d in pilot_rows.groupby("practitioner_type"):
        c, e = d[d.onboarding == "Call"], d[d.onboarding == "Email only"]
        est = c.first_within_60.mean() - e.first_within_60.mean()
        bc = rng.choice(c.first_within_60.to_numpy(), (n_boot, len(c))).mean(1)
        be = rng.choice(e.first_within_60.to_numpy(), (n_boot, len(e))).mean(1)
        lo, hi = np.percentile(bc - be, [2.5, 97.5])
        out.append((t, len(c), len(e), c.first_within_60.mean(), e.first_within_60.mean(), est, lo, hi))
    return pd.DataFrame(out, columns=["practitioner_type", "called", "email_only", "call_rate", "email_rate",
                                      "lift", "lift_low", "lift_high"]).sort_values("lift", ascending=False)


def smoothed_rate(train, keys, target, prior_weight=30):
    """Cell average of target by keys, pulled toward the overall average when a cell is small."""
    overall = train[target].mean()
    cell = train.groupby(keys)[target].agg(["sum", "count"]).reset_index()
    cell["score"] = (cell["sum"] + prior_weight * overall) / (cell["count"] + prior_weight)
    return cell[keys + ["score"]], overall


def main():
    RES.mkdir(exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET file_search_path = '{ROOT}'")
    con.execute((SQL / "00_views.sql").read_text())
    rng = np.random.default_rng(SEED)

    funnel = query(con, "01_funnel.sql").T.reset_index()
    funnel.columns = ["stage", "practitioners"]
    funnel["share_of_previous"] = funnel.practitioners / funnel.practitioners.shift(1)
    funnel["share_of_signups"] = funnel.practitioners / funnel.practitioners.iloc[0]
    funnel.to_csv(RES / "funnel.csv", index=False)

    by_type = query(con, "02_by_type.sql")
    by_type.to_csv(RES / "by_type.csv", index=False)
    query(con, "03_by_source.sql").to_csv(RES / "by_source.csv", index=False)
    before = query(con, "04_calls_before_pilot.sql")
    before.to_csv(RES / "calls_before_pilot.csv", index=False)
    payout = query(con, "06_payout.sql")
    payout.to_csv(RES / "payout.csv", index=False)
    winback = query(con, "07_winback.sql")
    winback.to_csv(RES / "winback.csv", index=False)
    base = query(con, "08_quarterly_base.sql").iloc[0]

    j = con.execute("SELECT * FROM journey ORDER BY practitioner_id").df()
    j["first_within_60"] = j.first_within_60.astype(float)

    # Randomised pilot
    pilot = j[j.in_pilot]
    lifts = pilot_lifts(pilot, rng)
    lifts.to_csv(RES / "pilot_lift_by_type.csv", index=False)
    c, e = pilot[pilot.onboarding == "Call"], pilot[pilot.onboarding == "Email only"]
    pilot_overall = c.first_within_60.mean() - e.first_within_60.mean()
    boot = (rng.choice(c.first_within_60.to_numpy(), (2000, len(c))).mean(1)
            - rng.choice(e.first_within_60.to_numpy(), (2000, len(e))).mean(1))
    old = before.set_index("onboarding").first_referral_rate
    old_gap = old["Call"] - old["Email only"]

    # Which half of delivered samples should get a call? Scored on last quarter's delivered samples.
    mature = j[j.mature]
    value = mature[mature.first_within_60 == 1].groupby(["practitioner_type", "practice_size"]).referrals_9_months.mean()
    q = j[(j.signup_date >= "2026-07-01") & (j.signup_date < "2026-10-01") & j.sample_delivered_date.notna()].copy()
    q["value_if_first"] = [value.get((t, s), np.nan) for t, s in zip(q.practitioner_type, q.practice_size)]
    q["value_if_first"] = q.value_if_first.fillna(mature[mature.first_within_60 == 1].referrals_9_months.mean())
    est_lift = lifts.set_index("practitioner_type").lift.clip(lower=0)
    likely, _ = smoothed_rate(j[(j.onboarding == "Email only") & (j.signup_date < "2026-10-01")],
                              ["practitioner_type", "source"], "first_within_60")
    q = q.merge(likely.rename(columns={"score": "chance_without_call"}), on=["practitioner_type", "source"], how="left")
    q["expected_gain"] = q.practitioner_type.map(est_lift) * q.value_if_first
    # Truth used to score each choice: the planted effect of a call (times the share of calls that connect)
    q["true_gain_first"] = q.practitioner_type.map({k: v[3] for k, v in g.TYPES.items()}) * g.CALL_COMPLETES
    q["true_gain_referrals"] = q.true_gain_first * q.value_if_first
    k = int(round(len(q) * CALL_SHARE))
    choices = {
        "In the order they sign up": q.sample(frac=1, random_state=SEED).head(k),
        "Most likely to refer": q.sort_values(["chance_without_call", "practitioner_id"], ascending=[False, True]).head(k),
        "Biggest gain from a call": q.sort_values(["expected_gain", "practitioner_id"], ascending=[False, True]).head(k),
    }
    calls = pd.DataFrame([(name, k, d.true_gain_first.sum(), d.true_gain_referrals.sum(),
                           d.true_gain_referrals.sum() * VALUE_PER_REFERRAL,
                           d.practitioner_type.isin(["Fertility clinic", "OB-GYN"]).mean())
                          for name, d in choices.items()],
                         columns=["who_gets_a_call", "calls", "extra_first_referrals", "extra_referrals_9_months",
                                  "extra_revenue", "share_clinics_and_obgyn"])
    calls.to_csv(RES / "call_priority.csv", index=False)
    order = q.sort_values(["expected_gain", "practitioner_id"], ascending=[False, True])
    call_list = order.groupby("practitioner_type").size().rename("delivered").to_frame()
    call_list["called_under_gain_rule"] = order.head(k).groupby("practitioner_type").size()
    call_list = call_list.fillna(0).astype(int).reset_index()
    call_list["share_called"] = call_list.called_under_gain_rule / call_list.delivered
    call_list.to_csv(RES / "call_share_by_type.csv", index=False)

    # Lead score for sales outreach at sign-up: trained on Jul to Dec 2025 sign-ups, tested on Jan to Mar 2026
    con.execute("""CREATE OR REPLACE TABLE six AS
        SELECT p.practitioner_id, coalesce(sum(r.referrals), 0) AS referrals_6_months
        FROM practitioners p LEFT JOIN referrals r ON r.practitioner_id = p.practitioner_id
             AND r.month <= p.signup_date + INTERVAL 180 DAY
        GROUP BY 1""")
    six = con.execute("SELECT * FROM six ORDER BY practitioner_id").df()
    s = j.merge(six, on="practitioner_id")
    train = s[s.signup_date < "2026-01-01"]
    test = s[(s.signup_date >= "2026-01-01") & (s.signup_date < "2026-04-01")].copy()
    keys = ["practitioner_type", "source", "practice_size"]
    score, overall = smoothed_rate(train, keys, "referrals_6_months")
    test = test.merge(score, on=keys, how="left")
    test["score"] = test.score.fillna(overall)
    test = test.sort_values(["score", "practitioner_id"], ascending=[False, True]).reset_index(drop=True)
    total = test.referrals_6_months.sum()
    top = int(len(test) * 0.2)
    lead = pd.Series({
        "test_signups": len(test),
        "top_fifth_share_of_referrals": test.head(top).referrals_6_months.sum() / total,
        "random_fifth_share": 0.2,
        "top_fifth_referrals_per_signup": test.head(top).referrals_6_months.mean(),
        "rest_referrals_per_signup": test.iloc[top:].referrals_6_months.mean(),
    })
    lead.to_csv(RES / "lead_score.csv", header=["value"])
    score.to_csv(RES / "lead_score_table.csv", index=False)

    # Next quarter's plan: Q3 2026 as the base, with the three changes applied
    gain_rule = calls.set_index("who_gets_a_call")
    extra_first = (gain_rule.loc["Biggest gain from a call", "extra_first_referrals"]
                   - gain_rule.loc["In the order they sign up", "extra_first_referrals"])
    wb = winback.set_index("contacted_after")
    early, contacted = wb.loc["60 to 89 days", "revived_rate"], wb.drop(index="Not contacted")
    current_rate = (contacted.quiet_spells * contacted.revived_rate).sum() / contacted.quiet_spells.sum()
    quarterly_quiet = winback.quiet_spells.sum() / 6   # quiet spells start over about six quarters
    plan = pd.Series({
        "base_signups": base.signed_up,
        "base_sample_delivered": base.sample_delivered,
        "base_first_referrals": base.first_referrals,
        "target_first_referrals": base.first_referrals + extra_first,
        "extra_first_referrals_from_call_rule": extra_first,
        "quiet_spells_per_quarter": quarterly_quiet,
        "winback_rate_now": current_rate,
        "winback_rate_at_60_89_days": early,
        "extra_wins_back_per_quarter": quarterly_quiet * 0.7 * (early - current_rate),
    })
    plan.to_csv(RES / "quarterly_plan.csv", header=["value"])

    f = funnel.set_index("stage")
    bt = by_type.set_index("practitioner_type")
    pay = payout.set_index("payout")
    calls_i = calls.set_index("who_gets_a_call")
    headline = pd.Series({
        "practitioners": len(j),
        "referrals_total": int(con.execute("SELECT sum(referrals) FROM referrals").fetchone()[0]),
        "mature_signups": f.loc["signed_up", "practitioners"],
        "delivered_to_first_share": f.loc["first_referral_60_days", "share_of_previous"],
        "signups_to_first_share": f.loc["first_referral_60_days", "share_of_signups"],
        "fertility_first_rate": bt.loc["Fertility clinic", "first_referral_rate"],
        "fertility_per_100": bt.loc["Fertility clinic", "referrals_per_100_signups"],
        "nutritionist_first_rate": bt.loc["Nutritionist", "first_referral_rate"],
        "nutritionist_per_100": bt.loc["Nutritionist", "referrals_per_100_signups"],
        "pilot_lift": pilot_overall,
        "pilot_lift_low": np.percentile(boot, 2.5),
        "pilot_lift_high": np.percentile(boot, 97.5),
        "old_gap": old_gap,
        "calls_per_quarter": k,
        "gain_rule_extra_referrals": calls_i.loc["Biggest gain from a call", "extra_referrals_9_months"],
        "order_rule_extra_referrals": calls_i.loc["In the order they sign up", "extra_referrals_9_months"],
        "likely_rule_extra_referrals": calls_i.loc["Most likely to refer", "extra_referrals_9_months"],
        "commission_first_rate": pay.loc["Commission", "first_referral_rate"],
        "discount_first_rate": pay.loc["Patient discount", "first_referral_rate"],
        "commission_stay": pay.loc["Commission", "still_referring_6_months"],
        "discount_stay": pay.loc["Patient discount", "still_referring_6_months"],
        "commission_per_100": pay.loc["Commission", "referrals_per_100_signups"],
        "discount_per_100": pay.loc["Patient discount", "referrals_per_100_signups"],
        "winback_early": early,
        "winback_late": wb.loc["240 days or more", "revived_rate"],
        "winback_none": wb.loc["Not contacted", "revived_rate"],
        "lead_top_fifth_share": lead.top_fifth_share_of_referrals,
        "gain_vs_order_referrals_per_year": 4 * (calls_i.loc["Biggest gain from a call", "extra_referrals_9_months"]
                                                 - calls_i.loc["In the order they sign up", "extra_referrals_9_months"]),
        "gain_vs_order_revenue_per_year": 4 * VALUE_PER_REFERRAL * (
            calls_i.loc["Biggest gain from a call", "extra_referrals_9_months"]
            - calls_i.loc["In the order they sign up", "extra_referrals_9_months"]),
        "extra_wins_back_per_quarter": plan["extra_wins_back_per_quarter"],
    })
    headline.to_csv(RES / "headline_numbers.csv", header=["value"])
    print(headline.round(3).to_string())
    print(calls.round(1).to_string())
    print(lifts.round(3).to_string())
    print(plan.round(1).to_string())


if __name__ == "__main__":
    main()
