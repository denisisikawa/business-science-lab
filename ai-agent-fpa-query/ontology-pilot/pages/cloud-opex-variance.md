# Cloud OPEX variance versus forecast

**Domain:** IT FP&A → Cloud OPEX  
**Status:** sample Page content for a synthetic sandbox. Assign a human owner and review it before publishing.  
**Related assets:** `unity_demo_cloud_opex_metrics` (certifiable measure source); `unity_demo_cloud_opex_facts` (synthetic driver evidence references).

## Definition

Actual cloud OPEX minus the approved forecast for the same closed month, scope and BRL currency. Positive means unfavourable spend above forecast; negative means below forecast. Do not replace a missing month with zero. The clear source for numbers is the metric view rather than a prior dashboard snapshot or an inferred snippet.

## Interpretation rules

- **Timing:** a reviewed change in posting period, not a change in ongoing spend. Do not carry it into the run rate. A reversal is not structural savings.
- **Recurring:** a reviewed, persistent underlying driver such as higher usage. Take it to the forecast owner for review; do not update the forecast automatically.
- **Unclassified:** evidence is absent or approval is pending. Report the amount but do not state a cause. A pending hypothesis is not approved evidence.
- Report timing, recurring and unclassified components with signs; they should sum to total variance. Cite the definition, metric asset, and approved evidence IDs used; don't cite an unapproved hypothesis as fact.

Keep transaction amounts and evidence IDs in the restricted views, not in this Page.
