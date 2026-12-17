-- Quiet spells: how often a practitioner starts referring again, by how long they had been quiet when contacted
SELECT CASE WHEN days_quiet_when_contacted IS NULL THEN 'Not contacted'
            WHEN days_quiet_when_contacted < 90 THEN '60 to 89 days'
            WHEN days_quiet_when_contacted < 150 THEN '90 to 149 days'
            WHEN days_quiet_when_contacted < 240 THEN '150 to 239 days'
            ELSE '240 days or more' END AS contacted_after,
       count(*) AS quiet_spells,
       avg(CASE WHEN revived THEN 1.0 ELSE 0 END) AS revived_rate
FROM winback GROUP BY 1 ORDER BY min(coalesce(days_quiet_when_contacted, 9999));
