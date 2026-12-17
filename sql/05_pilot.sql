-- Randomised pilot, May to Oct 2026 sign-ups with a delivered sample: call within 7 days vs email only
SELECT practitioner_type, onboarding, count(*) AS practitioners,
       sum(CASE WHEN first_within_60 THEN 1 ELSE 0 END) AS first_referrals
FROM journey WHERE in_pilot
GROUP BY 1, 2 ORDER BY 1, 2;
