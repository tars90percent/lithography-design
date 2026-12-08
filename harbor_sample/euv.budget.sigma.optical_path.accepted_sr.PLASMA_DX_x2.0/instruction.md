# First-order sigma of accepted_sr

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  What is the first-order (linear) sigma of the metric `accepted_sr` (accepted source solid angle (collector times condenser acceptance)) of budget `optical_path`, with the prior width of contributor `PLASMA_DX` scaled by 2.0 (its mean is unchanged) and every other contributor unchanged?  Report it in sr.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "sigma": "<number>"
}
```

- `sigma` is a number, graded with a relative tolerance of 1 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
