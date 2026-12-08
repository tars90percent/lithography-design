# Provenance of an entry

The knowledge base records what kind of source backs each entry and how confident it is in the entry.  For the entry below, what kind of source is it, and how confident is the knowledge base?

> The primary target of the Hyper-NA platform is a numerical aperture of 0.75, and a numerical aperture of 0.85 is also under investigation.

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
