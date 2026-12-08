# Order the steps: Model based mask design output

The steps of the procedure 'Model based mask design output' are listed below in a scrambled order.  Put them in the order in which they are done and answer with the numbers in that order.

1. Check the geometry against the mask rule set and against the model of the layer.
2. Compute the local geometry that the process needs for every feature of the layout.
3. Release the mask design together with the model based check result.
4. Report the features that cannot be met by the process.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "order": [
    "<string>",
    "..."
  ]
}
```

- `order` is a JSON array of strings.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
