# Variance share of VESSEL_EXPANSION

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) breakdown of the metric `spot_rel` (spot position along the reticle, relative to the field point (error)) of budget `optical_path`, with every contributor at its nominal prior, what share of the variance does contributor `VESSEL_EXPANSION` have?  Report a number between 0 and 1.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "share": "<number>"
}
```

- `share` is a number, graded with a relative tolerance of 2 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
