# Where do practitioners stall between signing up and referring patients?

**In one line:** two in three practitioners who get a free sample never refer a patient, and calling the ones a call actually helps brings four times the extra referrals of calling the keenest.

Verdana Health is a made-up company that sells an at-home hormone test through practitioners, from fertility clinics to nutritionists. They sign up, get a free sample, then refer patients with their own code. A team of three can call about half of them. Using 18 months of made-up data, this project finds where practitioners get stuck and where that team should spend its time.

## What I found

- **The biggest drop comes right after the sample arrives.** Only 32% of practitioners with a sample refer a patient within 60 days
- **The types that refer most often aren't the most valuable.** Only 12% of fertility clinics make a first referral, yet every 100 clinics bring 894 patients in nine months, 5.5 times as many as nutritionists
- **A call helps less than everyone thought.** In a fair test, a call added 5 points to first referrals, not the 8 the old numbers showed. It added 19 points for fertility clinics and nothing for midwives
- **Who gets the call matters most.** The same 1,229 calls bring about 2,990 extra referrals when aimed where a call helps, against 1,650 in sign-up order and 690 for the keenest

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/04_who_gets_a_call_dark.png">
  <img alt="Call where a call changes the outcome, not where it is easiest" src="charts/04_who_gets_a_call.png">
</picture>

**How to read it:** each bar is the same number of calls given to a different group. The purple bar calls the types where a call made the biggest difference.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/02_value_by_type_dark.png">
  <img alt="Fertility clinics rarely refer at first, but bring the most patients" src="charts/02_value_by_type.png">
</picture>

**How to read it:** bars show patients referred per 100 sign-ups. The small text under each name shows how many make a first referral at all.

## What I'd do

1. **Call fertility clinics, OB-GYNs and functional medicine first,** and send everyone else the email sequence. Keep a few calls random so the rule keeps being tested
2. **Contact every quiet practitioner by day 90.** Those contacted at 60 to 89 days came back 42% of the time, against 3% after 240 days
3. **Keep both payout options.** Commission brings faster first referrals, the discount keeps practitioners longer, and they end up level

See the [plan for next quarter](docs/quarterly_plan.md), the [HubSpot setup](docs/hubspot_pipeline.md) and the [outreach cadence](docs/outreach_cadence.md).

## Why it matters

Changing who gets the call adds about 5,350 patient referrals a year with no extra calls, roughly $1.28M if each patient is worth $240 a year.

## Words used here

- **First referral:** the first patient who orders with a practitioner's code
- **Fair test:** practitioners split at random into a call group and an email group, so the call is the only difference
- **Quiet:** referred before, but not in the last 60 days

<details>
<summary><b>The full analysis: method, detail and how to run it</b> (for technical readers)</summary>

### The data

`src/generate_data.py` creates 12,000 practitioner sign-ups from July 2025 to October 2026, 34,487 patient referrals by month, and 1,127 quiet spells, with a fixed seed. The effects the analysis should find are planted at known rates, so every finding can be checked against the truth. Funnel and value numbers use the mature cohort (sign-ups from July 2025 to March 2026, 5,048 practitioners), so everyone has at least nine months of history.

### Funnel by stage

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/01_funnel_dark.png">
  <img alt="Two in three practitioners with a sample never refer a patient" src="charts/01_funnel.png">
</picture>

### By practitioner type

| Type | Sign-ups | Sample delivered | First referral in 60 days | Referrals per 100 sign-ups (9 months) | Referrals per referrer | Still referring at 6 months |
|---|---|---|---|---|---|---|
| Fertility clinic | 289 | 62% | 12% | 894 | 71.8 | 69% |
| Functional medicine | 1,221 | 82% | 31% | 478 | 15.2 | 71% |
| Naturopath | 906 | 77% | 29% | 326 | 11.1 | 64% |
| OB-GYN | 648 | 59% | 8% | 326 | 39.8 | 68% |
| Midwife | 590 | 73% | 20% | 174 | 8.8 | 53% |
| Nutritionist | 906 | 79% | 30% | 162 | 5.4 | 41% |
| Acupuncturist | 488 | 70% | 15% | 97 | 6.5 | 47% |

By source, practitioners referred by another practitioner bring the most (406 referrals per 100 sign-ups) and paid social the least (215).

### The onboarding call pilot

From May 2026, practitioners with a delivered sample were randomly split between a call within 7 days and email only (4,388 practitioners). Before the pilot, reps chose who to call: those practitioners referred at 36.9% against 29.3% for email only, a 7.6 point gap. The randomised pilot shows the call's real effect is 5.0 points (95% bootstrap interval 2.3 to 7.9). The rest of the old gap came from who the reps picked.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/03_pilot_by_type_dark.png">
  <img alt="An onboarding call helps fertility clinics most, and some types not at all" src="charts/03_pilot_by_type.png">
</picture>

### Who gets a call

The three reps can call about half of delivered samples (1,229 a quarter). Three rules were scored on Q3 2026's delivered samples:

| Rule | How it ranks | Extra first referrals | Extra patient referrals in 9 months |
|---|---|---|---|
| In the order they sign up | A random half | 68 | 1,654 |
| Most likely to refer | Chance of a first referral without a call, by type and source | 56 | 691 |
| Biggest gain from a call | Pilot lift by type, times referrals per referrer by type and practice size | 97 | 2,991 |

Each rule is scored against the planted effect of a call (the lift times the 70% of calls that connect), so the comparison uses the truth rather than the estimates the rules were built from. "Most likely to refer" does worst because it sends calls to nutritionists and naturopaths, who refer at about the same rate either way.

### Lead score for sales outreach

A score built from practitioner type, source and practice size (cell averages of six-month referrals, pulled toward the overall average when a cell is small) was trained on July to December 2025 sign-ups and tested on January to March 2026. The top fifth of test sign-ups held 37% of their six-month referrals, against 20% for a random fifth. The score table is in `results/lead_score_table.csv`.

### Payout option

| Payout | First referral in 60 days | Still referring at 6 months | Referrals per 100 sign-ups (9 months) |
|---|---|---|---|
| Commission | 26% | 52% | 324 |
| Patient discount | 21% | 70% | 328 |

### Win-back timing

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/05_winback_timing_dark.png">
  <img alt="Quiet practitioners come back 4 times in 10 if contacted within 90 days" src="charts/05_winback_timing.png">
</picture>

### What would change the answer

- **The pilot by type has wide ranges.** The fertility clinic estimate (+19 points) rests on 229 practitioners. The ranking of types is more reliable than the exact lifts
- **The call rule works by type only.** A rule using practice size and source as well would likely do better, once the pilot has enough practitioners in each group
- **Revenue per referral is assumed** at $240 a year. It changes the dollar figures, not the ranking of the rules
- **Win-back timing was not randomised.** Practitioners contacted later may differ from those contacted early, so the 42% is an upper bound until a small test confirms it

### How to run it

```bash
pip install -r requirements.txt
cd src
python generate_data.py    # data/
python run_analysis.py     # results/
python make_charts.py      # charts/ (run again with CHART_THEME=dark for the dark versions)
python make_docs.py        # docs/quarterly_plan.md
cd .. && python -m pytest tests -q
```

### What's in the repo

| Path | What it holds |
|---|---|
| `src/generate_data.py` | The made-up practitioner program, with the effects planted |
| `sql/` | Numbered DuckDB queries: the shared views, funnel, type, source, calls before the pilot, pilot, payout, win-back and the quarterly base |
| `src/run_analysis.py` | Runs the queries, the pilot intervals, the call rules, the lead score test and the plan numbers |
| `src/make_charts.py`, `charts/` | Charts in light and dark |
| `src/make_docs.py`, `docs/` | The quarterly plan (generated), the HubSpot setup and the outreach cadence |
| `results/` | Every number in this README |
| `tests/` | Checks that a clean run reproduces the headline numbers |

### Tools

Python (pandas, NumPy), DuckDB SQL, matplotlib, pytest.

</details>
