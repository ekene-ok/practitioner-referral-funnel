-- Where practitioners stall: each stage as a share of the one before, mature cohort
SELECT count(*) AS signed_up,
       count(*) FILTER (WHERE sample_requested) AS requested_sample,
       count(*) FILTER (WHERE sample_delivered_date IS NOT NULL) AS sample_delivered,
       count(*) FILTER (WHERE first_within_60) AS first_referral_60_days,
       count(*) FILTER (WHERE first_within_60 AND referrals_first_90_days >= 3) AS active_3_in_90_days,
       count(*) FILTER (WHERE first_within_60 AND still_referring_6_months) AS still_referring_6_months
FROM journey WHERE mature;
