# Where an entry is used: Mirror tilt

Which part of the workspace uses the entry below?  Name the budget, the training environment or the check.

> Tilting a mirror by alpha rotates the reflected beam by 2 alpha, for every mirror in the path.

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
