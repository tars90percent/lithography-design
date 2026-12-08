# Range of thickness

In the relation for Resist absorption, `absorbed_fraction = 1 - exp(-alpha * thickness)`: over what range does the knowledge base draw thickness?  Give the low end, the high end and the units.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "lo": "<number>",
  "hi": "<number>",
  "units": "<string>"
}
```

- `lo` is a number, graded with a relative tolerance of 1 %.
- `hi` is a number, graded with a relative tolerance of 1 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
