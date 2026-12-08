# Where a model limitation matters: Illumination beam

Which part of the workspace uses the entry below?  Name the budget, the training environment or the check.

> The model traces one chief ray from the intermediate focus to the reticle.  The real beam is a cone - 13.9 degrees half-angle at the intermediate focus in this design, clipped to 10.8 degrees by the condenser.  Footprint clipping at the mirror edges, illumination uniformity and pupil effects are absent from the model.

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
