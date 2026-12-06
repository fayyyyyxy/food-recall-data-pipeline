-- Fact rows must equal the distinct nonmissing recall numbers in staging.
select
    (select count(distinct recall_number) from {{ ref('stg_food_recalls') }}) as expected_count,
    (select count(*) from {{ ref('fct_food_recalls') }}) as actual_count
where expected_count <> actual_count
