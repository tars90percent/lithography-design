# Where a model limitation matters: Machine

Which part of the workspace uses the entry below?  Name the budget, the training environment or the check.

> The healthy machine's residual errors are drawn from the effective priors of the optical_path budget.  Those priors are hypothetical; the budget's own text says none of it is ASML data.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "used_by": [
    "<string>",
    "..."
  ]
}
```

- `used_by` is a JSON array of strings.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
