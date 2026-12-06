-- Ineligible records must have no states; eligible records must have states.
select recall_number
from {{ ref('int_recall_distribution') }}
where (distribution_group <> 'Explicit U.S. states' and array_size(state_codes) <> 0)
   or (distribution_group = 'Explicit U.S. states' and array_size(state_codes) = 0)
