# Provenance of an entry

The knowledge base records what kind of source backs each entry and how confident it is in the entry.  For the entry below, what kind of source is it, and how confident is the knowledge base?

> A resist is qualified by exposing a dose and focus matrix, inspecting many fields per die for bridged and broken features and comparing the failure-free window of the candidate resists against the incumbent.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "source_type": "<A|B|C|D|E>",
  "confidence": "<A|B|C>"
}
```

- `source_type` is the letter of the option you choose.
- `confidence` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
