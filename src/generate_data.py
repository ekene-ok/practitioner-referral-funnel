"""Generates 18 months of made-up practitioner program data for Verdana Health, a fictional at-home hormone-testing company.

Practitioners sign up, request a free sample kit, get onboarded (by email, or by a call from one of three reps),
then refer patients with their own code. Each practitioner picks a payout at sign-up: a commission per referral,
or a discount passed on to their patients.

Planted at known rates, so the analysis can be checked against the truth:
- the biggest drop is between a delivered sample and a first patient referral
- practitioner types convert very differently, and the types that convert best are not the ones that refer the most
- an onboarding call helps some types a lot and others barely at all (a randomised pilot ran May to Dec 2026)
- before the pilot, reps chose who to call, and they picked practitioners who were likely to refer anyway
- commission practitioners refer sooner, discount practitioners stay longer
- win-back outreach to quiet practitioners works far better early than late

Writes data/practitioners.csv, data/referrals.csv and data/winback.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 41
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

START, END = pd.Timestamp("2025-07-01"), pd.Timestamp("2026-12-31")
PILOT_START = pd.Timestamp("2026-05-01")
N = 12_000

# type: share, asks for a sample, first referral within 60 days with email onboarding,
#       extra chance from a completed call, referrals a month while active, still referring 6 months later
TYPES = {
    "Functional medicine": (0.24, 0.85, 0.34, 0.10, 2.2, 0.70),
    "Naturopath":          (0.18, 0.80, 0.30, 0.08, 1.6, 0.65),
    "OB-GYN":              (0.12, 0.60, 0.12, 0.15, 4.5, 0.62),
    "Fertility clinic":    (0.06, 0.65, 0.16, 0.17, 7.0, 0.74),
    "Midwife":             (0.12, 0.75, 0.22, 0.06, 1.4, 0.55),
    "Nutritionist":        (0.18, 0.82, 0.36, 0.02, 0.9, 0.45),
    "Acupuncturist":       (0.10, 0.70, 0.20, 0.03, 1.1, 0.50),
}
# source: share, effect on the chance of a first referral
SOURCES = {
    "Inbound website": (0.30, 1.00),
    "Webinar": (0.25, 1.10),
    "Paid social": (0.20, 0.70),
    "Practitioner referral": (0.15, 1.35),
    "Conference": (0.10, 1.15),
}
SIZES = {"Solo": 0.7, "Small group": 1.0, "Multi-provider": 1.8}
SIZE_MIX = {"Fertility clinic": (0.10, 0.35, 0.55), "OB-GYN": (0.20, 0.45, 0.35)}
DEFAULT_MIX = (0.50, 0.35, 0.15)
PAYOUT = {"Commission": (0.55, 1.15, 0.80), "Patient discount": (0.45, 0.85, 1.12)}  # share, first referral, 6-month stay
CALL_COMPLETES = 0.70
WINBACK = [(60, 89, 0.30), (90, 149, 0.18), (150, 239, 0.09), (240, 400, 0.04)]  # days quiet when contacted, revive
NO_WINBACK = 0.02


def pick(rng, options, probs, n):
    return rng.choice(list(options), size=n, p=np.array(probs) / sum(probs))


def main():
    rng = np.random.default_rng(SEED)
    DATA.mkdir(exist_ok=True)
    days = (END - START).days - 75   # last sign-ups still get time for a sample to arrive
    # sign-ups grow over time as the program gets known
    t = rng.beta(1.6, 1.0, N)
    signup = START + pd.to_timedelta(np.floor(t * days), unit="D")
    ptype = pick(rng, TYPES, [v[0] for v in TYPES.values()], N)
    source = pick(rng, SOURCES, [v[0] for v in SOURCES.values()], N)
    size = np.array([rng.choice(list(SIZES), p=SIZE_MIX.get(p, DEFAULT_MIX)) for p in ptype])
    payout = pick(rng, PAYOUT, [v[0] for v in PAYOUT.values()], N)

    p = pd.DataFrame({"practitioner_id": [f"P{i:05d}" for i in range(N)], "signup_date": signup,
                      "practitioner_type": ptype, "source": source, "practice_size": size, "payout": payout})
    p = p.sort_values("signup_date").reset_index(drop=True)
    p["practitioner_id"] = [f"P{i:05d}" for i in range(N)]

    ask = np.array([TYPES[x][1] for x in p.practitioner_type])
    p["sample_requested"] = rng.random(N) < ask
    delivered = p.sample_requested & (rng.random(N) < 0.95)
    p["sample_delivered_date"] = pd.NaT
    p.loc[delivered, "sample_delivered_date"] = p.loc[delivered, "signup_date"] + pd.to_timedelta(
        rng.integers(3, 12, delivered.sum()), unit="D")

    # Onboarding. Before the pilot, reps called about a third, choosing bigger practices and warmer sources.
    # In the pilot, delivered samples were randomly split between a call within 7 days and email only.
    base = (np.array([TYPES[x][2] for x in p.practitioner_type])
            * np.array([SOURCES[s][1] for s in p.source])
            * np.array([PAYOUT[x][1] for x in p.payout]))
    keen = (np.array([SIZES[s] for s in p.practice_size]) * np.array([SOURCES[s][1] for s in p.source])
            * np.array([TYPES[x][2] for x in p.practitioner_type]))
    in_pilot = delivered & (p.signup_date >= PILOT_START)
    p["in_pilot"] = in_pilot
    call_prob = np.clip(0.08 + 0.9 * (keen / keen.max()), 0, 0.9)
    called = np.where(in_pilot, rng.random(N) < 0.5, delivered & (rng.random(N) < call_prob))
    p["onboarding"] = np.where(~delivered, "No sample", np.where(called, "Call", "Email only"))
    completed = called & (rng.random(N) < CALL_COMPLETES)
    p["call_completed"] = completed

    lift = np.array([TYPES[x][3] for x in p.practitioner_type])
    p_first = np.clip(base + lift * completed, 0, 0.95)
    first = delivered & (rng.random(N) < p_first)
    first_day = p.sample_delivered_date + pd.to_timedelta(rng.gamma(2.0, 9.0, N).clip(2, 60).astype(int), unit="D")
    p["first_referral_date"] = pd.NaT
    p.loc[first, "first_referral_date"] = first_day[first]
    p.loc[p.first_referral_date > END, "first_referral_date"] = pd.NaT

    # Monthly referrals while active; quiet spells can be won back once
    rows, wb = [], []
    months_end = END.to_period("M")
    for r in p.dropna(subset=["first_referral_date"]).itertuples():
        rate = TYPES[r.practitioner_type][4] * SIZES[r.practice_size]
        stay6 = min(TYPES[r.practitioner_type][5] * PAYOUT[r.payout][2], 0.97)
        churn = 1 - stay6 ** (1 / 6)
        m = r.first_referral_date.to_period("M")
        won_back = False
        first_month = True
        while m <= months_end:
            n = max(1, rng.poisson(rate)) if first_month else rng.poisson(rate)
            first_month = False
            rows.append((r.practitioner_id, m.to_timestamp(), n))
            if rng.random() < churn:
                quiet_from = (m + 1).to_timestamp()
                lapse = quiet_from + pd.Timedelta(days=60)
                if lapse > END or won_back:
                    break
                reached = rng.random() < 0.7
                day = int(rng.integers(60, 330)) if reached else None
                if reached and quiet_from + pd.Timedelta(days=day) > END:
                    day, reached = None, False
                chance = next(c for lo, hi, c in WINBACK if lo <= day <= hi) if reached else NO_WINBACK
                revived = rng.random() < chance
                wb.append((r.practitioner_id, r.practitioner_type, r.payout, quiet_from, day, revived))
                if not revived:
                    break
                won_back = True
                m = (quiet_from + pd.Timedelta(days=day or 120)).to_period("M")
                continue
            m += 1

    ref = pd.DataFrame(rows, columns=["practitioner_id", "month", "referrals"])
    winback = pd.DataFrame(wb, columns=["practitioner_id", "practitioner_type", "payout", "quiet_from",
                                        "days_quiet_when_contacted", "revived"])
    p.drop(columns=[]).to_csv(DATA / "practitioners.csv", index=False)
    ref.to_csv(DATA / "referrals.csv", index=False)
    winback.to_csv(DATA / "winback.csv", index=False)
    print(f"{len(p):,} practitioners, {ref.referrals.sum():,} patient referrals, {len(winback):,} quiet spells")


if __name__ == "__main__":
    main()
