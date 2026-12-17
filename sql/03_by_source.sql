-- First referral rate and value by lead source, mature cohort
SELECT source, count(*) AS signed_up,
       avg(CASE WHEN first_within_60 THEN 1.0 ELSE 0 END) AS first_referral_rate,
       sum(referrals_9_months) * 100.0 / count(*) AS referrals_per_100_signups
FROM journey WHERE mature GROUP BY 1 ORDER BY referrals_per_100_signups DESC;
