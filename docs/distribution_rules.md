# Distribution rules

Use `distribution_pattern` to identify reported distribution states. Do not use the firm's address.

## Group assignment

Apply these rules in order; the first match wins:

| Order | Group | Rule |
|---|---|---|
| 1 | Needs review | Exclusions, unknown/unclear wording, or references to attachments or press releases |
| 2 | Reported nationwide | Explicit wording such as nationwide or all states |
| 3 | Needs review | Mixed-country wording, including Canada or international distribution |
| 4 | Explicit U.S. states | Recognizable state names or eligible uppercase state codes |
| 5 | State detail unavailable | No match; domestic-only or online-only wording is not enough |

- Ignore the phrases “no foreign distribution” and “no international distribution” when checking for foreign locations. They mean the product was not distributed internationally.
- “Nationwide and Canada” is grouped as **Reported nationwide**.
- “Nationwide except RI” or “distribution unknown” is grouped as **Needs review**, even if the description also mentions nationwide distribution.

## State matching

Match full state names regardless of case. Match uppercase codes as separate words; ambiguous codes such as IN and OR require list context. Keep West Virginia separate from Virginia and Washington DC separate from Washington state.

`int_recall_distribution` keeps one row per recall. `bridge_recall_states` contains recall/state pairs only for the Explicit U.S. states group. See [the SQL model](../dbt/models/marts/int_recall_distribution.sql) for exact rules.

## Interpretation and limits

- Nationwide records are counted separately, not added to every state.
- A recall distributed to several states counts once in each state. Adding state counts will double-count some recalls.
- Zero means no extracted mentions, not no distribution.
- These are project-defined keyword rules, not an FDA classification. Unusual wording, foreign locations, and shared descriptions covering several products can cause errors or missed states.
- The record explorer can filter by state or distribution group and keyword together. “All records” removes the geographic restriction; sidebar filters still apply.
