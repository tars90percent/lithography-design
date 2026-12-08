# Close a requirement with one contributor

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  Budget `optical_path` carries the requirement REQ-ILL-SPOT: the first-order (linear) sigma of `spot_rel` (spot position along the reticle, relative to the field point (error)) must not exceed 2.5e-05 m.  If the prior width of exactly one contributor is scaled by 0.7 and everything else stays the same, which contributor brings the first-order sigma to or below the limit and has the largest share of the variance among those that do?  Give the contributor id, or `none` if no single contributor does.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "contributor": "<string>"
}
```


The file must contain that object and nothing else.  A missing or unreadable file scores 0.
