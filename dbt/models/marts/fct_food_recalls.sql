-- Project-defined categories; see docs/reason_categories.md for rules and limitations.
with deduplicated as (
    select *
    from {{ ref('stg_food_recalls') }}
    where not is_missing_recall_number
    qualify row_number() over (
        partition by recall_number
        order by extracted_at desc, report_date desc, reason_for_recall, product_description
    ) = 1
)

select
    *,
    date_trunc('month', report_date)::date as report_month,
    case
        when regexp_like(reason_for_recall, '.*(allergen|((does not declare|not declared|not listed).*(salmon|almond|walnut|pecan|cashew|pistachio|hazelnut|milk|egg|peanut|soy|wheat|sesame|fish|shellfish))|((undeclared|not declared|unlabeled|unlabelled).*(milk|egg|peanut|tree nut|almond|walnut|pecan|cashew|pistachio|hazelnut|soy|wheat|sesame|fish|shellfish))|((milk|egg|peanut|tree nut|soy|wheat|sesame|fish|shellfish).*(not declared|not listed|not disclosed|not declare))).*', 'is')
            then 'Allergens'
        when regexp_like(reason_for_recall, '.*(listeria|l[. ]+monocytogenes|salmonella|e[. ]*coli|escherichia|cyclospora|cronobacter|clostridium|botulin|hepatitis|norovirus|pathogen|bacterial contamination|microbial contamination|microbiological contamination).*', 'is')
            then 'Microbial contamination'
        when regexp_like(reason_for_recall, '.*(foreign (material|object|matter)|extraneous|metal|glass|plastic|rubber|stone|wood fragment|pieces of a pen).*', 'is')
            then 'Foreign material'
        when regexp_like(reason_for_recall, '.*(\\blead\\b|arsenic|cadmium|mercury|pesticid|herbicid|haloxyfop|benzene|chemical contamination|incorrect chemical|detergent|muscimol|yellow oleander|mycotoxin|aflatoxin|patulin|histamine|scombrotoxin|sulfite|sulphite|unapproved (food |color |colour )?additive|unauthorized (food |color |colour )?additive|yellow (no[. ]*)?[56]|red (no[. ]*)?40|reach truck).*', 'is')
            then 'Chemical contamination'
        when regexp_like(reason_for_recall, '.*(insanitary|unsanitary|sanitation|sanitizer|sanitiser|temperature|under.?process|under.?cook|inadequate process|improper process|lack of process|process deviation|refrigerat|without inspection|not inspected|gmp|manufacturing practice|pasteuri).*', 'is')
            then 'Processing / storage'
        when regexp_like(reason_for_recall, '.*(label|misbrand|packag|undeclared|not declared|container|seal integrity).*', 'is')
            then 'Labeling / packaging'
        else 'Other / unclear'
    end as reason_category
from deduplicated
