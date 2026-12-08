# Collector sr

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

What solid angle does the collector subtend as seen from the plasma?  Report it in steradians.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "value": "<number>"
}
```

- `value` is a number, graded with a relative tolerance of 0.5 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
