# First-order sigma of overlay

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  What is the first-order (linear) sigma of the metric `overlay` (overlay error at the wafer) of budget `overlay`, with the prior width of contributor `METRO_FRAME_DRIFT` scaled by 0.5 (its mean is unchanged) and every other contributor unchanged?  Report it in m.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "sigma": "<number>"
}
```

- `sigma` is a number, graded with a relative tolerance of 1 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
