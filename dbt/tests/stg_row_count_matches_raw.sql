-- A passing test returns no rows. Staging must preserve every raw record.
select
    (select count(*) from {{ source('food_recalls_raw', 'food_recalls') }}) as raw_count,
    (select count(*) from {{ ref('stg_food_recalls') }}) as staging_count
where raw_count <> staging_count
