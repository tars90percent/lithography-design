# Review an error-budget document

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

Review the error-budget documents below.  A document has a header (row 0) and a table of contributors (rows 1 to n).  Exactly one defect was planted in each document.  Flag every defect as [document index, row, type]; row 0 is the header.  The types:

- LIMIT: the limit in the header differs from the limit of the requirement.
- CLAIM: the total in the header does not follow from the contributions, or the claim word (closes / does not close) contradicts the total and the limit.
- PRIOR_UNIT: the unit of the prior does not match the dimension of the quantity.
- SENSITIVITY: the stated share does not follow from the contribution and the total.
- DUPLICATE: a contributor id appears twice.
- CALIBRATION: the evidence word in the claim differs from the evidence column.
- CORRELATION: a row states a correlation although the header assumes independent contributors.
- LINK: a row refers to a requirement that the document does not list.

A flag on a row without a defect counts against the score, which is (hits - false alarms) divided by the number of planted defects.

Document 0:

optical_path / beam_angle_to_pob   requirement REQ-ILL-ANGLE: rms 10.0 urad
header: limit 10 urad, total 6.57 urad, closes, contributors independent
  id                 quantity  sigma      sens.        contrib.     share    evidence  correlation            requirement
  PLASMA_DZ          length    300 nm     0.0135 urad/nm 4.06 urad    0.38222  assumed   0                      REQ-ILL-ANGLE
  R2_TILT            angle     1 urad     2 urad/urad  2 urad       0.09275  inferred  0                      REQ-ILL-ANGLE
  FFM_TILT           angle     1 urad     -2 urad/urad -2 urad      0.09275  measured  rho +0.3 with REST     REQ-ILL-ANGLE
  R1_TILT            angle     1 urad     -2 urad/urad -2 urad      0.09275  assumed   0                      REQ-ILL-ANGLE
  PFM_TILT           angle     1 urad     2 urad/urad  2 urad       0.09275  measured  0                      REQ-ILL-ANGLE
  R3_TILT            angle     1 urad     -2 urad/urad -2 urad      0.09275  assumed   0                      REQ-ILL-ANGLE
  C0_TILT            angle     1 urad     2 urad/urad  2 urad       0.09275  measured  0                      REQ-ILL-ANGLE
  C0_DZ              length    1000 nm    -0.000952 urad/nm -0.952 urad  0.02102  vendor    0                      REQ-ILL-ANGLE
  IF_ALIGN_DZ        length    1000 nm    0.000952 urad/nm 0.952 urad   0.02102  inferred  0                      REQ-ILL-ANGLE
  REST               none      -          -            0.911 urad   0.01924  assumed   0                      REQ-ILL-ANGLE

Document 1:

overlay / overlay   requirement REQ-OVL-3SIGMA: rms 0.3 nm
header: limit 0.3 nm, total 0.477 nm, does not close, contributors independent
  id                 quantity  sigma      sens.        contrib.     share    evidence  correlation            requirement
  RET_XY_POS         length    0.6 nm     0.25 nm/nm   0.15 nm      0.19356  inferred  0                      REQ-OVL-3SIGMA
  WAFER_ALIGN        length    0.15 nm    1 nm/nm      0.15 nm      0.19356  vendor    0                      REQ-OVL-3SIGMA
  LENS_DISTORTION    length    0.13 nm    1 nm/nm      0.13 nm      0.14538  inferred  0                      REQ-OVL-3SIGMA
  WST_XY_POS         length    0.12 nm    1 nm/nm      0.12 nm      0.12388  vendor    0                      REQ-OVL-3SIGMA
  RET_ALIGN          length    0.4 nm     0.25 nm/nm   0.1 nm       0.08603  assumed   0                      REQ-OVL-3SIGMA
  STAGE_SERVO_BROADBAND length    0.09 nm    1 nm/nm      0.09 nm      0.06968  assumed   0                      REQ-OVL-3SIGMA
  ALIGN_MARK_ASYMMETRY length    0.08 nm    1 nm/nm      0.08 nm      0.05506  vendor    0                      REQ-OVL-3SIGMA
  LENS_HEATING_DRIFT length    0.08 nm    1 nm/nm      0.08 nm      0.05506  assumed   0                      REQ-OVL-3SIGMA
  REST               none      -          -            0.0951 nm    0.07780  assumed   0                      REQ-OVL-3SIGMA

Document 2:

focus / focus   requirement REQ-FOCUS-3SIGMA: rms 20.0 nm
header: limit 20 nm, total 23.3 nm, does not close, contributors independent
  id                 quantity  sigma      sens.        contrib.     share    evidence  correlation            requirement
  WAFER_FLATNESS     length    15 nm      1 nm/nm      15 nm        0.41474  vendor    0                      REQ-FOCUS-3SIGMA
  LENS_FOCUS_DRIFT   length    10 nm      1 nm/nm      10 nm        0.18433  assumed   0                      REQ-FOCUS-3SIGMA
  WST_Z_POS          length    8 nm       1 nm/nm      8 nm         0.11797  vendor    0                      REQ-FOCUS-3SIGMX
  LENS_HEATING       length    8 nm       1 nm/nm      8 nm         0.11797  inferred  0                      REQ-FOCUS-3SIGMA
  STAGE_Z_BROADBAND  length    6 nm       1 nm/nm      6 nm         0.06636  inferred  0                      REQ-FOCUS-3SIGMA
  LEVEL_SENSOR       length    5 nm       1 nm/nm      5 nm         0.04608  assumed   0                      REQ-FOCUS-3SIGMA
  FRAME_THERMAL      length    5 nm       1 nm/nm      5 nm         0.04608  assumed   0                      REQ-FOCUS-3SIGMA
  RET_Z_POS          length    30 nm      0.0625 nm/nm 1.87 nm      0.00645  assumed   0                      REQ-FOCUS-3SIGMA
  REST               none      -          -            0.125 nm     0.00003  assumed   0                      REQ-FOCUS-3SIGMA

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "flags": [
    [
      0,
      0,
      "<string>"
    ],
    "..."
  ]
}
```

- `flags` is a JSON array of [document, row, type] triples.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
