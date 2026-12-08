# Align the illuminator rig

## Rig card: Illuminator alignment rig

Rig id: `rig-plant-s14`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card (euvds.gym.plant).

### Hardware

29 motorised alignments of the illuminator optical path (six mirror tilts, twelve mirror shifts, the condenser radius, the vessel expansion trim, two intermediate-focus alignments, two plasma positioners, three reticle alignments) and twelve sensors: spot position along the reticle, beam angle to the projection optics axis, accepted source solid angle, beam landing positions on mirrors 2 to 6, intermediate focus position along and across the beam, collector solid angle, incidence angle on the reticle.

### Software

euvds.gym.plant (Plant, add_fault, readout, channel_values); Python 3 with numpy.

### Environment

Clean-room floor at 20 degC.  The model is static: one measurement after the actuators have settled.

### Calibration

Every sensor reads the deviation from the nominal layout; the actuator zero is the nominal position.  The residual errors of the machine are those of seed 14.

### State of the rig

Machine seed 14.  Faults present: IF_DX with magnitude -6.158e-05 m; VESSEL_ROTATION with magnitude 3.263e-05 rad.  The twelve sensors now read (deviation from the nominal layout, in the units of the sensor):

| sensor | units | reading |
|---|---|---|
| spot | m | 0.0001186 |
| angle | rad | 1.313e-07 |
| dose | sr | -0.02592 |
| lat2 | m | -2.61e-05 |
| lat3 | m | 7.095e-05 |
| lat4 | m | -8.94e-05 |
| lat5 | m | 0.0001266 |
| lat6 | m | -0.0001322 |
| ifx | m | -6.213e-05 |
| ifz | m | -5.698e-06 |
| src | sr | -0.02599 |
| ret | rad | 1.264e-06 |

### Procedure

1. Read the twelve sensors.  2. Choose one value per actuator, in the units of the parameter (rad for a tilt, m for a shift or a position, a fraction for the vessel expansion).  3. The rig applies the values (clipped to the actuator ranges) and reports the largest ratio of a production sensor to its limit.

### Response of the rig

euvds.gym.plant: the sensor values follow from the optical-path model for the sum of the residual errors, the faults and the actuator values; the dose error is the relative change of the accepted source solid angle.

### Measurement uncertainty

The emulator is noise-free.  On hardware the sensor noise would be 0.5 um for the spot, 0.5 urad for the angle and 0.003 sr for the dose.

### Acceptance

The ratio of the spot deviation to 25 um, of the angle deviation to 10 urad and of the relative dose error to 2 % is at most 1.

### Safety

Actuator ranges: C0_DISTANCE +- 0.005, COL_R +- 0.0005, IF_ALIGN_DX +- 0.0005, IF_ALIGN_DZ +- 0.0005, PLASMA_DX +- 5e-05, PLASMA_DZ +- 5e-05, RETICLE_DX +- 0.0001, RETICLE_DZ +- 0.0001, RETICLE_TILT +- 0.001, VESSEL_EXPANSION +- 0.0005, dr_IL1 +- 0.0005, dx_IL1 +- 0.0005, dx_IL2 +- 0.0005, dx_IL3 +- 0.0005, dx_IL4 +- 0.0005, dx_IL5 +- 0.0005, dx_IL6 +- 0.0005, dz_IL1 +- 0.0005, dz_IL2 +- 0.0005, dz_IL3 +- 0.0005, dz_IL4 +- 0.0005, dz_IL5 +- 0.0005, dz_IL6 +- 0.0005, tilt_IL1 +- 0.0005, tilt_IL2 +- 0.0005, tilt_IL3 +- 0.0005, tilt_IL4 +- 0.0005, tilt_IL5 +- 0.0005, tilt_IL6 +- 0.0005.  A value outside the range is clipped.

### Data format

answer.json: {"config": {"<parameter>": <number>}}

Set the actuators so that the three production sensors (spot, angle, dose) are inside their limits.  Only the parameters named in the safety section are accepted.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "C0_DISTANCE": "<number>",
    "COL_R": "<number>",
    "IF_ALIGN_DX": "<number>",
    "IF_ALIGN_DZ": "<number>",
    "PLASMA_DX": "<number>",
    "PLASMA_DZ": "<number>",
    "RETICLE_DX": "<number>",
    "RETICLE_DZ": "<number>",
    "RETICLE_TILT": "<number>",
    "VESSEL_EXPANSION": "<number>",
    "dr_IL1": "<number>",
    "dx_IL1": "<number>",
    "dx_IL2": "<number>",
    "dx_IL3": "<number>",
    "dx_IL4": "<number>",
    "dx_IL5": "<number>",
    "dx_IL6": "<number>",
    "dz_IL1": "<number>",
    "dz_IL2": "<number>",
    "dz_IL3": "<number>",
    "dz_IL4": "<number>",
    "dz_IL5": "<number>",
    "dz_IL6": "<number>",
    "tilt_IL1": "<number>",
    "tilt_IL2": "<number>",
    "tilt_IL3": "<number>",
    "tilt_IL4": "<number>",
    "tilt_IL5": "<number>",
    "tilt_IL6": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
