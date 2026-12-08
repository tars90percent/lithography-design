# Affected part: Reticle

Which part of the machine does the following concern?  Give the object name or names as they appear in the uncertainty register of the model.

> The 6 degree incidence on the reticle is a design value of the model (REQ-048).  Mask three-dimensional effects (FM-007) depend on it and are not modelled.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "objects": [
    "<string>",
    "..."
  ]
}
```

- `objects` is a JSON array of strings.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
