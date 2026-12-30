# Claim denial prediction

A reviewer can inspect 307 of the 3,079 claims in this simulated test period. Ranking by logistic regression identifies **121** eventual first-pass denials. A checklist finds **103** using the same budget.

![Model performance and review capacity](../docs/model.png)

## What the model knows

Payer, product, documentation, authorization, coverage and first-order status are available at submission. Payment history for the claim, balances, age and decisions are excluded. Training covers 17,704 claims through June 2026. A one-month gap lets the training labels mature before the August–October test.

| Review decision at 10% capacity | Denied | Accepted |
|---|---:|---:|
| Selected | 121 | 186 |
| Outside queue | 203 | 2,569 |

The model catches 37.3% of all 324 denials. In a higher-capacity queue covering 25% of claims, the advantage over the checklist falls to just one denial. Because a logistic process generated the labels, this experiment demonstrates evaluation and triage design. Real-world performance remains unknown.

[Model code](model.py) · [Capacity comparison](../outputs/capacity.csv) · [Metrics](../outputs/metrics.json) · [Run both projects](../README.md#reproduce-both-projects)
