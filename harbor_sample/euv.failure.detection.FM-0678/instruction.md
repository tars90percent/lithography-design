# Detection of a failure mode

Failure mode: Position error of a proportional only position loop - In a proportional integral proportional structure the tracking error of the position is zero for a constant reference, while a structure that does not have an integrator in the position branch leaves a steady-state error.

How is it detected?

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "answer": "<string>"
}
```

- `answer` is free text; it is scored on the points it makes, not on wording.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
