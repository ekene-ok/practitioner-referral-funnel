"""Writes the next-quarter plan with targets (docs/quarterly_plan.md) from results/."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES, DOCS = ROOT / "results", ROOT / "docs"


def pct(v):
    return f"{v:.0%}"


def main():
    DOCS.mkdir(exist_ok=True)
    plan = pd.read_csv(RES / "quarterly_plan.csv", index_col=0)["value"].astype(float)
    h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"].astype(float)
    calls = pd.read_csv(RES / "call_share_by_type.csv").sort_values("share_called", ascending=False)
    bt = pd.read_csv(RES / "by_type.csv").set_index("practitioner_type")

    base_rate = plan["base_first_referrals"] / plan["base_sample_delivered"]
    target_rate = plan["target_first_referrals"] / plan["base_sample_delivered"]
    lines = [
        "# Practitioner program: plan for next quarter",
        "",
        "Verdana Health (made-up company and data) | Prepared for the Head of Business Development",
        "",
        "## The short version",
        "",
        f"- **Biggest leak:** only {pct(h['delivered_to_first_share'])} of practitioners who receive a sample refer a "
        "patient within 60 days. Everything in this plan targets that step or the months after it",
        f"- **Change 1, who gets an onboarding call:** call where a call changes the outcome. With the same "
        f"{int(h['calls_per_quarter']):,} calls a quarter, that adds about "
        f"{plan['extra_first_referrals_from_call_rule']:.0f} first referrals and "
        f"{h['gain_rule_extra_referrals'] - h['order_rule_extra_referrals']:,.0f} more patient referrals over nine "
        "months than calling in sign-up order",
        f"- **Change 2, win-back within 90 days:** quiet practitioners contacted at 60 to 89 days come back "
        f"{pct(h['winback_early'])} of the time, against {pct(plan['winback_rate_now'])} with today's timing. That is "
        f"about {plan['extra_wins_back_per_quarter']:.0f} more practitioners back each quarter",
        "- **Change 3, sales outreach by lead score:** work new sign-ups from the top of the score down. The top fifth "
        f"held {pct(h['lead_top_fifth_share'])} of patient referrals in a test on sign-ups the score had not seen",
        "",
        "## Targets",
        "",
        "| Measure | Last quarter (Q3 2026) | Target next quarter | How we get there |",
        "|---|---|---|---|",
        f"| Sign-ups | {plan['base_signups']:,.0f} | {plan['base_signups']:,.0f} | Hold steady; growth is not the "
        "constraint |",
        f"| Samples delivered | {plan['base_sample_delivered']:,.0f} | {plan['base_sample_delivered']:,.0f} | No change |",
        f"| First referrals within 60 days | {plan['base_first_referrals']:,.0f} ({pct(base_rate)} of samples) | "
        f"{plan['target_first_referrals']:,.0f} ({target_rate:.1%} of samples) | Onboarding calls go where they "
        "change the outcome |",
        f"| Quiet practitioners contacted within 90 days | Mixed timing | All of them | Automatic task at 60 days quiet |",
        f"| Practitioners won back | {plan['quiet_spells_per_quarter'] * 0.7 * plan['winback_rate_now']:.0f} | "
        f"{plan['quiet_spells_per_quarter'] * 0.7 * plan['winback_rate_now'] + plan['extra_wins_back_per_quarter']:.0f}"
        " | Contact at 60 to 89 days |",
        "",
        "## Who gets an onboarding call",
        "",
        "Share of each practitioner type the reps would call under the new rule, from last quarter's delivered samples:",
        "",
        "| Practitioner type | Samples delivered | Called under the new rule | Share called | First referral rate |",
        "|---|---|---|---|---|",
        *[f"| {r.practitioner_type} | {r.delivered:,} | {r.called_under_gain_rule:,} | {pct(r.share_called)} | "
          f"{pct(bt.loc[r.practitioner_type, 'first_referral_rate'])} |" for r in calls.itertuples()],
        "",
        "Practitioners who are not called still get the email onboarding sequence in "
        "[outreach_cadence.md](outreach_cadence.md).",
        "",
        "## Keep both payout options",
        "",
        f"Commission practitioners make a first referral more often ({pct(h['commission_first_rate'])} against "
        f"{pct(h['discount_first_rate'])}), while discount practitioners are more likely to still be referring at six "
        f"months ({pct(h['discount_stay'])} against {pct(h['commission_stay'])}). Per 100 sign-ups the two end up level "
        f"({h['commission_per_100']:,.0f} and {h['discount_per_100']:,.0f} referrals in nine months), so pushing "
        "everyone to one option would not add patients. Check this again once the program has two full years of data.",
        "",
        "## Review rhythm",
        "",
        "- **Weekly:** calls made against the call list, first referrals from last month's samples, quiet practitioners "
        "past 60 days without contact",
        "- **Monthly:** funnel by practitioner type and source, and whether the call list still matches the pilot",
        "- **Quarterly:** targets above, and a fresh randomised check on a small share of calls so the call rule keeps "
        "being tested",
        "",
        "## What could change these targets",
        "",
        "- The pilot ran for six months. The fertility clinic result is the strongest, but its range is wide",
        "- Revenue per referral is assumed at $240 a year; the plan's ranking does not depend on it",
        "- If sign-ups shift toward one practitioner type, rebuild the call list from that quarter's mix",
        "",
    ]
    (DOCS / "quarterly_plan.md").write_text("\n".join(lines))
    print("docs/quarterly_plan.md written")


if __name__ == "__main__":
    main()
