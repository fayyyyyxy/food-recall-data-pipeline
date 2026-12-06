-- Conservative text extraction, not a complete distribution-geography dataset.
-- See docs/distribution_rules.md for priority and known limitations.
with states as (
    select column1::varchar as state_code, column2::varchar as state_name
    from values
        ('AL', 'Alabama'),
        ('AK', 'Alaska'),
        ('AZ', 'Arizona'),
        ('AR', 'Arkansas'),
        ('CA', 'California'),
        ('CO', 'Colorado'),
        ('CT', 'Connecticut'),
        ('DE', 'Delaware'),
        ('FL', 'Florida'),
        ('GA', 'Georgia'),
        ('HI', 'Hawaii'),
        ('ID', 'Idaho'),
        ('IL', 'Illinois'),
        ('IN', 'Indiana'),
        ('IA', 'Iowa'),
        ('KS', 'Kansas'),
        ('KY', 'Kentucky'),
        ('LA', 'Louisiana'),
        ('ME', 'Maine'),
        ('MD', 'Maryland'),
        ('MA', 'Massachusetts'),
        ('MI', 'Michigan'),
        ('MN', 'Minnesota'),
        ('MS', 'Mississippi'),
        ('MO', 'Missouri'),
        ('MT', 'Montana'),
        ('NE', 'Nebraska'),
        ('NV', 'Nevada'),
        ('NH', 'New Hampshire'),
        ('NJ', 'New Jersey'),
        ('NM', 'New Mexico'),
        ('NY', 'New York'),
        ('NC', 'North Carolina'),
        ('ND', 'North Dakota'),
        ('OH', 'Ohio'),
        ('OK', 'Oklahoma'),
        ('OR', 'Oregon'),
        ('PA', 'Pennsylvania'),
        ('RI', 'Rhode Island'),
        ('SC', 'South Carolina'),
        ('SD', 'South Dakota'),
        ('TN', 'Tennessee'),
        ('TX', 'Texas'),
        ('UT', 'Utah'),
        ('VT', 'Vermont'),
        ('VA', 'Virginia'),
        ('WA', 'Washington'),
        ('WV', 'West Virginia'),
        ('WI', 'Wisconsin'),
        ('WY', 'Wyoming'),
        ('DC', 'District of Columbia')
),
prepared as (
    select
        recall_number,
        distribution_pattern,
        coalesce(distribution_pattern, '') as original_text,
        lower(coalesce(distribution_pattern, '')) as description_lower
    from {{ ref('fct_food_recalls') }}
),
flags as (
    select
        *,
        regexp_like(description_lower,
            '.*(except|exclud|not distributed|not sold|unknown|unclear|see attached|see attachment|see press release).*', 's') as needs_review,
        regexp_like(description_lower,
            '.*(nation[ -]?wide|nationally|all (50|fifty) states|all states|all (us|u[.]s[.]|united states) states|throughout the united states).*', 's') as is_nationwide,
        -- Remove explicit negative foreign statements before looking for mixed geography.
        regexp_like(
            regexp_replace(description_lower, 'no (foreign|international) distribution', ''),
            '.*(canada|canadian|mexico|foreign|international|export|worldwide|global|china|japan|korea|philippines|singapore|hong kong|bermuda|europe|australia|united kingdom|england|germany|france|netherlands).*', 's'
        ) as mixed_country_wording
    from prepared
),
matched as (
    select
        f.recall_number,
        array_agg(s.state_code) within group (order by s.state_code) as candidate_state_codes
    from flags f
    join states s on (
        regexp_like(
            case
                when s.state_code = 'VA' then replace(f.description_lower, 'west virginia', '')
                when s.state_code = 'WA' then regexp_replace(f.description_lower, 'washington[ ,]+d[.]?c[.]?', '')
                else f.description_lower
            end,
            '.*(^|[^a-z])' || lower(s.state_name) || '([^a-z]|$).*', 's'
        )
        or (
            s.state_code not in ('IN', 'OR', 'ME', 'HI', 'OK')
            and regexp_like(f.original_text, '.*(^|[^A-Za-z])' || s.state_code || '([^A-Za-z]|$).*', 's')
        )
        or (
            s.state_code in ('IN', 'OR', 'ME', 'HI', 'OK')
            and regexp_like(f.original_text, '.*(^|[,;(]| and ) *' || s.state_code || ' *([,;)]|$).*', 's')
        )
        or (s.state_code = 'DC' and regexp_like(f.description_lower, '.*washington[ ,]+d[.]?c[.]?.*', 's'))
    )
    group by f.recall_number
),
classified as (
    select
        f.recall_number,
        f.distribution_pattern,
        coalesce(m.candidate_state_codes, array_construct()) as candidate_state_codes,
        case
            when f.needs_review then 'Needs review'
            when f.is_nationwide then 'Reported nationwide'
            when f.mixed_country_wording then 'Needs review'
            when array_size(m.candidate_state_codes) > 0 then 'Explicit U.S. states'
            else 'State detail unavailable'
        end as distribution_group
    from flags f
    left join matched m on f.recall_number = m.recall_number
)
select
    recall_number,
    distribution_pattern,
    distribution_group,
    -- Never expose candidate states as mapped states for excluded groups.
    case when distribution_group = 'Explicit U.S. states'
        then candidate_state_codes else array_construct()
    end as state_codes
from classified
