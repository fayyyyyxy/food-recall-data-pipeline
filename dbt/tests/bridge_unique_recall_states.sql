select recall_number, state_code
from {{ ref('bridge_recall_states') }}
group by recall_number, state_code
having count(*) > 1
