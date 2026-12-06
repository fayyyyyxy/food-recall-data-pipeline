-- Keep all source rows. Records without recall numbers are flagged for review.
with cleaned as (
    select
        nullif(trim(raw_record:recall_number::varchar), '') as recall_number,
        nullif(trim(raw_record:event_id::varchar), '') as event_id,
        try_to_date(raw_record:report_date::varchar, 'YYYYMMDD') as report_date,
        try_to_date(raw_record:recall_initiation_date::varchar, 'YYYYMMDD') as recall_initiation_date,
        nullif(trim(raw_record:classification::varchar), '') as classification,
        nullif(trim(raw_record:reason_for_recall::varchar), '') as reason_for_recall,
        nullif(trim(raw_record:product_description::varchar), '') as product_description,
        nullif(trim(raw_record:recalling_firm::varchar), '') as recalling_firm,
        nullif(upper(trim(raw_record:state::varchar)), '') as firm_state,
        nullif(trim(raw_record:country::varchar), '') as firm_country,
        nullif(trim(raw_record:distribution_pattern::varchar), '') as distribution_pattern,
        extracted_at
    from {{ source('food_recalls_raw', 'food_recalls') }}
)

select
    *,
    recall_number is null as is_missing_recall_number
from cleaned
