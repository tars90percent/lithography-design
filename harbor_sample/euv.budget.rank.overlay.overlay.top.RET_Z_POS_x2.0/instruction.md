# Largest contributor after loosening RET_Z_POS

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) breakdown of the metric `overlay` (overlay error at the wafer) of budget `overlay`, with the prior width of contributor `RET_Z_POS` scaled by 2.0 and every other contributor unchanged, which contributor has the largest share of the variance?  Give the contributor id.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "contributor": "<string>"
}
```


The file must contain that object and nothing else.  A missing or unreadable file scores 0.
