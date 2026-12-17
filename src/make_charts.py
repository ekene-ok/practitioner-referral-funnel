"""Charts for the README, from results/. Run with CHART_THEME=dark as well for the dark-mode versions."""
from pathlib import Path
import sys

import matplotlib
import pandas as pd

matplotlib.rcParams["text.parse_math"] = False
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_style as b

ROOT = Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "charts"
HL = b.PROJECT["practitioner-referral-funnel"]
SRC = "made-up Verdana Health practitioner program, 12,000 sign-ups, Jul 2025 to Dec 2026"
STAGES = {"signed_up": "Signed up", "requested_sample": "Asked for a sample", "sample_delivered": "Sample delivered",
          "first_referral_60_days": "First patient referral", "active_3_in_90_days": "3+ referrals in 90 days",
          "still_referring_6_months": "Still referring at 6 months"}


def main():
    OUT.mkdir(exist_ok=True)
    h = pd.read_csv(RES / "headline_numbers.csv", index_col=0)["value"].astype(float)

    # 1. Funnel
    f = pd.read_csv(RES / "funnel.csv")
    fig, ax = b.chart(height=4.8, label_in=2.4)
    b.titles(fig, f"Two in three practitioners with a sample never refer a patient",
             "Practitioners at each stage, sign-ups from Jul 2025 to Mar 2026 (each followed for nine months or more)")
    subs = [""] + [f"{r:.0%} of the stage before" for r in f.share_of_previous[1:]]
    b.hbar(ax, [STAGES[s] for s in f.stage], f.practitioners.tolist(), {3}, lambda v: f"{v:,.0f}", HL,
           sublabels=subs, room=0.6)
    b.note_after(ax, f"{f.practitioners[3]:,.0f}", "the biggest drop")
    b.credit(fig, SRC)
    b.save(fig, OUT / "01_funnel.png")

    # 2. Value by practitioner type
    t = pd.read_csv(RES / "by_type.csv")
    fig, ax = b.chart(height=5.4, label_in=2.4)
    b.titles(fig, "Fertility clinics rarely refer at first, but bring the most patients",
             "Patient referrals in the first nine months, per 100 practitioners who sign up")
    hi = {int(t.index[t.practitioner_type == "Fertility clinic"][0])}
    b.hbar(ax, t.practitioner_type.tolist(), t.referrals_per_100_signups.tolist(), hi, lambda v: f"{v:,.0f}", HL,
           sublabels=[f"{r:.0%} make a first referral" for r in t.first_referral_rate], room=0.7)
    b.note_after(ax, f"{h['fertility_per_100']:,.0f}",
                 f"{h['fertility_per_100'] / h['nutritionist_per_100']:.1f} times nutritionists")
    b.credit(fig, SRC)
    b.save(fig, OUT / "02_value_by_type.png")

    # 3. Pilot lift by type
    p = pd.read_csv(RES / "pilot_lift_by_type.csv").reset_index(drop=True)
    fig, ax = b.chart(height=5.6, label_in=2.4, xaxis="ticks")
    b.titles(fig, "An onboarding call helps fertility clinics most, and some types not at all",
             f"Extra first referrals from a call within 7 days, in percentage points (randomised pilot; "
             f"{h['pilot_lift'] * 100:+.1f} points overall)")
    b.dotrange(ax, p.practitioner_type.tolist(), (p.lift * 100).tolist(), (p.lift_low * 100).tolist(),
               (p.lift_high * 100).tolist(), {0}, lambda v: "0" if round(v) == 0 else f"{v:+.0f}", HL,
               sublabels=[f"{c:.0%} with a call, {e:.0%} without" for c, e in zip(p.call_rate, p.email_rate)])
    b.credit(fig, SRC + "; lines show 95% ranges")
    b.save(fig, OUT / "03_pilot_by_type.png")

    # 4. Who gets a call
    c = pd.read_csv(RES / "call_priority.csv")
    fig, ax = b.chart(height=3.4, label_in=2.6)
    gain = c.extra_referrals_9_months
    b.titles(fig, "Call where a call changes the outcome, not where it is easiest",
             f"Extra patient referrals over nine months from one quarter's {int(c.calls[0]):,} onboarding calls, by who gets called")
    b.hbar(ax, c.who_gets_a_call.tolist(), gain.tolist(), {2}, lambda v: f"{v:,.0f}", HL,
           sublabels=["first come, first called", "the best chance of referring anyway",
                      "expected change from a call, times patients"], room=0.7)
    b.note_after(ax, f"{gain[2]:,.0f}", f"{gain[2] / gain[0]:.1f} times calling in order")
    b.credit(fig, "made-up Verdana Health data; scored against the planted effect of a call")
    b.save(fig, OUT / "04_who_gets_a_call.png")

    # 5. Win-back timing
    w = pd.read_csv(RES / "winback.csv")
    fig, ax = b.chart(height=4.2, label_in=0.4, xaxis=True)
    b.titles(fig, "Quiet practitioners come back 4 times in 10 if contacted within 90 days",
             "Share of quiet practitioners who started referring again, by how long they had been quiet when contacted")
    b.vbar(ax, [{"240 days or more": "240 days\nor more", "Not contacted": "Not\ncontacted"}.get(x, x.replace(" days", "\ndays")) for x in w.contacted_after],
           (w.revived_rate * 100).tolist(), {0}, lambda v: f"{v:.0f}%", HL)
    b.credit(fig, SRC)
    b.save(fig, OUT / "05_winback_timing.png")


if __name__ == "__main__":
    main()
