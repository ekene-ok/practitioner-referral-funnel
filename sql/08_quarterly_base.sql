-- The most recent full quarter of sign-ups with 60-day outcomes known (Q3 2026), the base for next quarter's plan
SELECT count(*) AS signed_up,
       count(*) FILTER (WHERE sample_delivered_date IS NOT NULL) AS sample_delivered,
       count(*) FILTER (WHERE first_within_60) AS first_referrals,
       count(*) FILTER (WHERE onboarding = 'Call') AS calls
FROM journey WHERE signup_date >= DATE '2026-07-01' AND signup_date < DATE '2026-10-01';
