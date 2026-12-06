select
    (select count(*) from {{ ref('fct_food_recalls') }}) as expected_count,
    (select count(*) from {{ ref('int_recall_distribution') }}) as actual_count
where expected_count <> actual_count
