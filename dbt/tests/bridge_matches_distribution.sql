with expected as (
    select d.recall_number, s.value::varchar as state_code
    from {{ ref('int_recall_distribution') }} d,
        lateral flatten(input => d.state_codes) s
    where d.distribution_group = 'Explicit U.S. states'
)
select coalesce(e.recall_number, b.recall_number) as recall_number
from expected e
full outer join {{ ref('bridge_recall_states') }} b
    on e.recall_number = b.recall_number and e.state_code = b.state_code
where e.recall_number is null or b.recall_number is null
