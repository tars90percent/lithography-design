# Which model limitation of Illuminator vessel?

Which of the following is a limitation of the workspace model concerning Illuminator vessel?

- A. Thermal deformation is one uniform, isotropic expansion about the vessel centre.  Real deformation is non-uniform and time dependent, and the mirrors are heated directly by the beam (FM-006, FM-019).
- B. The lateral channels are the chief ray's landing positions on mirrors 2 to 6.  A real alignment sensor measures a footprint, and the first mirror's channel is identically zero in the model (RULE-007).
- C. The model's collector subtends 3.14 sr.  The source paper shows a sample collector with 5.5 sr and says that typically only a hemisphere of about 2 pi sr is usable (REQ-037).
- D. Fault magnitudes are illustrative (20 to 200 urad tilts, 30 to 200 um mirror shifts, 10 to 50 ppm of vessel expansion, 20 to 100 um of reticle shift, 1 to 4 mm of lost collector or condenser radius) and chosen so that every class is separable from every other by at least two noise sigmas of a difference reading at its smallest magnitude (RULE-014, the closest pair is 2.1 sigma apart, 5.1 sigma at typical magnitudes).  The budget's own hypothetical residual after alignment is 1 urad and 1 um.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "choice": "<A|B|C|D>"
}
```

- `choice` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
