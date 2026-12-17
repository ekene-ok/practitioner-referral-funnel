# HubSpot setup for the practitioner program

How the funnel in this project would live in HubSpot, so the weekly numbers come straight from the CRM and every practitioner has a clear next step and owner.

## One pipeline, seven stages

Each practitioner is a contact linked to a company (their practice). The program runs as a deal pipeline called **Practitioner program**, one deal per practice.

| Stage | Enters when | Leaves when | Owner |
|---|---|---|---|
| 1. Signed up | Program form submitted | Sample requested, or 30 days pass | Marketing (automated) |
| 2. Sample requested | Sample form submitted | Shipping marks it delivered | Operations |
| 3. Sample delivered | Delivery confirmed | Onboarding call held or email sequence finished | Rep if on the call list, otherwise automated |
| 4. First referral | First patient order with the practitioner's code | 3 referrals within 90 days, or 90 days pass | Rep |
| 5. Active | 3+ referrals within 90 days of the first | 60 days with no referral | Customer Success |
| 6. Quiet | 60 days with no referral | A new referral, or 240 days pass | Customer Success |
| 7. Closed, not referring | 60 days after delivery with no referral, or 240 days quiet | A new referral reopens the deal | None |

Stage 3 to stage 4 is where two in three practitioners stall, so it gets the most automation and the only rep calls.

## Properties

| Property | Type | Set by | Used for |
|---|---|---|---|
| Practitioner type | Dropdown (7 values) | Sign-up form | Segmenting every report, the call list |
| Practice size | Dropdown: solo, small group, multi-provider | Sign-up form | Lead score |
| Lead source | Dropdown, with the referring practitioner's ID when it applies | Form and tracking | Lead score, referral tracking |
| Payout option | Dropdown: commission, patient discount | Sign-up form | Payout, retention reporting |
| Referral code | Single line text | Created at sign-up | Matching patient orders to practitioners |
| Lead score | Number | Workflow, from the score table in `results/lead_score_table.csv` | Sales outreach order |
| On call list | Yes / no | Workflow, from the call rule | Rep task queue |
| Onboarding method | Dropdown: call, email only | Rep or workflow | Checking the call rule against results |
| First referral date | Date | Order sync | Stage 4, time to first referral |
| Referrals, last 30 and 90 days | Number | Order sync, rolled up daily | Stage 5 and 6 rules |
| Days since last referral | Number | Calculated property | Win-back timing |
| Test group | Dropdown: call, email only, not in test | Workflow | Keeping a small randomised check running |

## Workflows

1. **Sample follow-up:** when a sample is delivered, start the email sequence. If the practitioner is on the call list, create a rep task due within 7 days
2. **Call list:** when a sample is delivered, set *On call list* from practitioner type (the types where the pilot showed a call helps), filling the reps' weekly capacity in order of expected gain
3. **Small ongoing test:** put 10% of practitioners who would be called into *email only*, so the call rule keeps being checked against real results
4. **First referral:** when the first order with their code arrives, move to stage 4, notify the rep, and send the "what to expect next" email
5. **Quiet at 60 days:** move to stage 6 and create a Customer Success task the same day. Contacting within 90 days is the target
6. **Practitioner referrals:** when a sign-up names a referring practitioner, link the two contacts and credit the referrer in the monthly report

## Reports for the weekly review

- Funnel by stage and practitioner type, for sign-ups from 60 to 90 days ago (so each has had time to refer)
- Call list: tasks due, done and overdue by rep
- Quiet practitioners past 60 days with no contact logged
- First referral rate for *call* vs *email only* inside the ongoing test
