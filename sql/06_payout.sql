-- Commission vs patient discount, mature cohort
SELECT payout, count(*) AS signed_up,
       avg(CASE WHEN first_within_60 THEN 1.0 ELSE 0 END) AS first_referral_rate,
       avg(CASE WHEN still_referring_6_months THEN 1.0 ELSE 0 END) FILTER (WHERE first_within_60) AS still_referring_6_months,
       sum(referrals_9_months) * 100.0 / count(*) AS referrals_per_100_signups
FROM journey WHERE mature GROUP BY 1 ORDER BY 1;
