# Largest contributor of max_incidence

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) breakdown of the metric `max_incidence` (largest angle of incidence on the six illuminator mirrors) of budget `optical_path`, with every contributor at its nominal prior, which contributor has the second-largest share of the variance?  Give the contributor id.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "contributor": "<string>"
}
```


The file must contain that object and nothing else.  A missing or unreadable file scores 0.
