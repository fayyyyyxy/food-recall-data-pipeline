# Recall reason categories

These are project-defined keyword categories, not official FDA reason codes.
FDA's original `classification` is kept separately.

## Rules

Match `reason_for_recall` without case sensitivity. Apply categories in the order
below; the first match wins. Exact expressions are in
[fct_food_recalls.sql](../dbt/models/marts/fct_food_recalls.sql).

| Priority | Category | Matching examples |
|---|---|---|
| 1 | Allergens | Allergen wording, or named allergens with undeclared/missing-label wording |
| 2 | Microbial contamination | Listeria, Salmonella, E. coli, Cyclospora, Cronobacter, botulism-related terms |
| 3 | Foreign material | Foreign objects, metal, glass, plastic, rubber, stones |
| 4 | Chemical contamination | Lead, pesticides, herbicides, chemical residues, selected toxins and additives |
| 5 | Processing / storage | Insanitary conditions, temperature problems, inadequate processing or pasteurization |
| 6 | Labeling / packaging | Labeling, misbranding, packaging, container or seal issues |
| 7 | Other / unclear | No rule matched |

## Sources

Accessed December 5, 2026:

- [FDA: Food Recalls: What You Need to Know](https://www.fda.gov/food/buy-store-serve-safe-food/food-recalls-what-you-need-know): examples of microorganisms, foreign objects, and undeclared allergens.
- [FDA: Strengthening Food Safety through Root Cause Analysis](https://www.fda.gov/food/outbreaks-foodborne-illness/strengthening-food-safety-through-root-cause-analysis): biological, chemical, and physical hazards.

These sources inform the broad categories. The exact keywords and priority order
are project choices, not an FDA-provided classification algorithm.

## Limitations

- Keywords describe reported reasons, including potential hazards; they do not confirm contamination or establish root causes. Unusual wording, negation, and multiple issues can cause misclassification.
- Allergen rules require allergen wording or a named allergen with missing-label context; `undeclared` alone is insufficient. Sulfites are grouped under chemical issues.
- Raw and staging retain missing recall numbers; the fact table excludes them and keeps one row per recall number.
- An event may span several categories or months. Calculate distinct events from `event_id`; do not sum grouped distinct-event counts.
