# Recall reason categories

This project groups recall reasons using keyword rules. These groups are separate
from the original FDA classification, such as Class I or Class II.

## Rules

Search the text in `reason_for_recall`, ignoring uppercase and lowercase
differences. Check the categories in the order below and use the first match.
Each record gets one category. The exact rules are in
[fct_food_recalls.sql](../dbt/models/marts/fct_food_recalls.sql).

| Priority | Category | Matching examples |
|---|---|---|
| 1 | Allergens | “Allergen,” or wording such as “undeclared milk” or “egg not listed” |
| 2 | Microbial contamination | Listeria, Salmonella, E. coli, Cyclospora, Cronobacter, botulism-related terms |
| 3 | Foreign material | Foreign objects, metal, glass, plastic, rubber, stones |
| 4 | Chemical contamination | Lead, pesticides, herbicides, chemical residues, selected toxins and additives |
| 5 | Processing / storage | Unsanitary conditions, incorrect temperatures, or processing and pasteurization problems |
| 6 | Labeling / packaging | Labeling, misbranding, packaging, container or seal issues |
| 7 | Other / unclear | No rule matched |

## Sources

Accessed December 5, 2026:

- [FDA: Food Recalls: What You Need to Know](https://www.fda.gov/food/buy-store-serve-safe-food/food-recalls-what-you-need-know): examples of microorganisms, foreign objects, and undeclared allergens.
- [FDA: Strengthening Food Safety through Root Cause Analysis](https://www.fda.gov/food/outbreaks-foodborne-illness/strengthening-food-safety-through-root-cause-analysis): biological, chemical, and physical hazards.

FDA sources helped guide the category choices. This project defines its own
keywords and matching order; FDA did not provide these rules.

## Limitations and counting

- The rules use the reported reason text. A possible hazard does not mean contamination was confirmed. Different wording or descriptions with several issues can lead to a wrong category.
- “Undeclared” alone does not mean an allergen. The text must mention an allergen or name one with missing-label wording. Sulfites are placed in the chemical category.
- Records without a recall number stay in the raw and staging tables but are left out of the fact table. The fact table keeps one row per recall number.
- One recall event can include several products in different categories or months. Adding event counts across those groups may count the same event more than once. Count unique `event_id` values across all selected records instead.
