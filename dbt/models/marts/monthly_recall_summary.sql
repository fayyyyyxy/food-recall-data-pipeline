-- One row per report month, project reason category, and FDA classification.
select
    report_month,
    reason_category,
    classification,
    count(*) as product_recall_count
from {{ ref('fct_food_recalls') }}
group by report_month, reason_category, classification
