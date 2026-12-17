-- Conversion and value by practitioner type, mature cohort
SELECT practitioner_type,
       count(*) AS signed_up,
       avg(CASE WHEN sample_delivered_date IS NOT NULL THEN 1 ELSE 0 END) AS sample_rate,
       avg(CASE WHEN first_within_60 THEN 1.0 ELSE 0 END) AS first_referral_rate,
       sum(referrals_9_months) * 100.0 / count(*) AS referrals_per_100_signups,
       avg(referrals_9_months) FILTER (WHERE first_within_60) AS referrals_per_referrer,
       avg(CASE WHEN still_referring_6_months THEN 1.0 ELSE 0 END) FILTER (WHERE first_within_60) AS still_referring_6_months
FROM journey WHERE mature
GROUP BY 1 ORDER BY referrals_per_100_signups DESC;
