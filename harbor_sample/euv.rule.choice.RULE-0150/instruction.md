# Which rule explains this?

Which design rule explains the following observation?

> Bake band around the pump

- A. The interpolation factor of an encoder has to be chosen so that the output frequency stays inside the interface and the controller limits at the maximum speed of the axis, because a 20 um pitch interpolated to 1 nm needs twenty thousand counts per pitch.
- B. To avoid the ray vignetting of a high numerical aperture objective, a reasonable range of solutions for the tilt angle of each mirror is determined by a real ray calculation, and the optimal tilt angles are the ones with the smallest composite RMS wavefront error.
- C. The overlay tool and the scanner have to be compared with the same target and with the tool induced shift of each of them corrected, so that the similarity index measures the tool difference and not the measurement setup.
- D. No radiant heat source should see the inlet of the pump during the bake, because a turbomolecular pump is limited to about 100 to 120 degC at its flange while the section itself is baked far above that.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "choice": "<A|B|C|D>"
}
```

- `choice` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
