-- Before the pilot, reps chose who to call. The raw gap mixes the call's effect with who got picked.
SELECT onboarding, count(*) AS practitioners,
       avg(CASE WHEN first_within_60 THEN 1.0 ELSE 0 END) AS first_referral_rate
FROM journey
WHERE NOT in_pilot AND sample_delivered_date IS NOT NULL AND signup_date < DATE '2026-05-01'
GROUP BY 1 ORDER BY 1;
