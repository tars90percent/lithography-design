# Budget metric: p95 of beam_angle_to_pob

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  Budget `optical_path` has 29 contributors.  Run it with 10000 Monte Carlo samples and seed 7, with the prior width of contributor `R3_TILT` scaled by 0.5 (its mean is unchanged) and every other contributor unchanged.  What is the 95th percentile of the absolute deviation from the nominal value of the metric `beam_angle_to_pob` (beam angle to the POB axis (error))?  Report it in rad.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "value": "<number>"
}
```

- `value` is a number, graded with a relative tolerance of 3 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
