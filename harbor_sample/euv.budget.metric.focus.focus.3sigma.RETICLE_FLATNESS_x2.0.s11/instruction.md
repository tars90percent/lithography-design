# Budget metric: 3sigma of focus

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  Budget `focus` has 9 contributors.  Run it with 10000 Monte Carlo samples and seed 11, with the prior width of contributor `RETICLE_FLATNESS` scaled by 2.0 (its mean is unchanged) and every other contributor unchanged.  What is three times the root-mean-square deviation from the nominal value of the metric `focus` (defocus at the wafer)?  Report it in m.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "value": "<number>"
}
```

- `value` is a number, graded with a relative tolerance of 3 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
