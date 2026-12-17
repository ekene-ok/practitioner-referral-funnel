-- Shared views. Mature cohort: sign-ups from Jul 2025 to Mar 2026, so every practitioner has at least nine months of history.
CREATE OR REPLACE VIEW practitioners AS SELECT * FROM read_csv_auto('data/practitioners.csv');
CREATE OR REPLACE VIEW referrals AS SELECT * FROM read_csv_auto('data/referrals.csv');
CREATE OR REPLACE VIEW winback AS SELECT * FROM read_csv_auto('data/winback.csv');

CREATE OR REPLACE VIEW journey AS
SELECT p.*,
       p.signup_date < DATE '2026-04-01' AS mature,
       p.first_referral_date IS NOT NULL
         AND p.first_referral_date <= p.sample_delivered_date + INTERVAL 60 DAY AS first_within_60,
       coalesce((SELECT sum(r.referrals) FROM referrals r
                 WHERE r.practitioner_id = p.practitioner_id
                   AND r.month < p.first_referral_date + INTERVAL 90 DAY), 0) AS referrals_first_90_days,
       coalesce((SELECT sum(r.referrals) FROM referrals r
                 WHERE r.practitioner_id = p.practitioner_id
                   AND r.month <= p.signup_date + INTERVAL 270 DAY), 0) AS referrals_9_months,
       EXISTS (SELECT 1 FROM referrals r
               WHERE r.practitioner_id = p.practitioner_id
                 AND r.month >= date_trunc('month', p.first_referral_date) + INTERVAL 6 MONTH
                 AND r.referrals > 0) AS still_referring_6_months
FROM practitioners p;
