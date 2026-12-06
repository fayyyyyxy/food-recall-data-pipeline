select
    report_month,
    reason_category,
    classification
from {{ ref('monthly_recall_summary') }}
group by report_month, reason_category, classification
having count(*) > 1
