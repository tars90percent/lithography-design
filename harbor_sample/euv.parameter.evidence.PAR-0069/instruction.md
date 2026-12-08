# Evidence behind a statement

A knowledge base records how far the source of each entry was verified.  How far was the source of this entry verified?

> The plasma enhanced atomic layer deposition of the oxide capping layer was run below 25 mTorr with an oxygen and argon mixture of 91 to 9.

- A. page-opened: the page was fetched and read
- B. search-index-text: the text of the page as returned by a search tool
- C. snippet-only: only a search snippet was seen
- D. inference: no source

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "choice": "<A|B|C|D>"
}
```

- `choice` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
