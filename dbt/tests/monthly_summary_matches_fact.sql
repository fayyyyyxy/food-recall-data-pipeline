-- Compare each group's count, including groups missing from either table.
with expected as (
    select
        report_month,
        reason_category,
        classification,
        count(*) as product_recall_count
    from {{ ref('fct_food_recalls') }}
    group by report_month, reason_category, classification
)

select
    expected.product_recall_count as expected_count,
    actual.product_recall_count as actual_count
from expected
full outer join {{ ref('monthly_recall_summary') }} as actual
    on expected.report_month = actual.report_month
    and expected.reason_category = actual.reason_category
    and expected.classification = actual.classification
where expected.product_recall_count is null
    or actual.product_recall_count is null
    or expected.product_recall_count <> actual.product_recall_count
