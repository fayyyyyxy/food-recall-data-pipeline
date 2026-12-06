-- One product recall may appear in several states; state counts are not additive.
select
    d.recall_number,
    s.value::varchar as state_code
from {{ ref('int_recall_distribution') }} d,
    lateral flatten(input => d.state_codes) s
where d.distribution_group = 'Explicit U.S. states'
