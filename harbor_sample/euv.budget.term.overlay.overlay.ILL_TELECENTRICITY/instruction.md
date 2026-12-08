# First-order term of ILL_TELECENTRICITY

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) breakdown of the metric `overlay` (overlay error at the wafer) of budget `overlay`, with every contributor at its nominal prior, what is the term of contributor `ILL_TELECENTRICITY`, that is its sensitivity times the sigma of its prior?  Report it with its sign, in m.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "term": "<number>"
}
```

- `term` is a number, graded with a relative tolerance of 1 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
