# Diagnose a machine-level fault

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The illuminator model, its twelve sensors and the fault classes are in euvds.gym.plant.  A machine was measured twice: once in a healthy state (baseline) and once now (reading).  Both are deviations from the nominal layout, in the units of the sensor.

| sensor | units | baseline | reading | noise of a difference |
|---|---|---|---|---|
| spot | m | 3.073e-05 | 0.0006086 | 7.07e-07 |
| angle | rad | 6.983e-06 | 9.571e-05 | 7.07e-07 |
| dose | sr | -0.02059 | -0.01528 | 0.00424 |
| lat2 | m | -5.409e-06 | -0.0002415 | 1.41e-06 |
| lat3 | m | 1.609e-05 | 0.0003778 | 1.41e-06 |
| lat4 | m | -1.581e-05 | -0.0004173 | 1.41e-06 |
| lat5 | m | 2.721e-05 | 0.0005453 | 1.41e-06 |
| lat6 | m | -2.354e-05 | -0.0005451 | 1.41e-06 |
| ifx | m | -7.351e-06 | -7.01e-06 | 7.07e-07 |
| ifz | m | 8.693e-07 | -6.408e-05 | 7.07e-07 |
| src | sr | 0.002542 | 0.001678 | 0.00424 |
| ret | rad | 7.354e-06 | 0.0001264 | 2.83e-05 |

Candidate fault classes: IL1_TILT (tilt of IL_Condenser_C0, rad, repair: actuate), IL1_DX (shift of IL_Condenser_C0, m, repair: actuate), IL1_DZ (shift of IL_Condenser_C0, m, repair: actuate), IL2_TILT (tilt of IL_FieldFacetMirror, rad, repair: actuate), IL2_DX (shift of IL_FieldFacetMirror, m, repair: actuate), IL2_DZ (shift of IL_FieldFacetMirror, m, repair: actuate), IL3_TILT (tilt of IL_PupilFacetMirror, rad, repair: actuate), IL3_DX (shift of IL_PupilFacetMirror, m, repair: actuate), IL3_DZ (shift of IL_PupilFacetMirror, m, repair: actuate), IL4_TILT (tilt of IL_Relay_R1, rad, repair: actuate), IL4_DX (shift of IL_Relay_R1, m, repair: actuate), IL4_DZ (shift of IL_Relay_R1, m, repair: actuate), IL5_TILT (tilt of IL_Relay_R2, rad, repair: actuate), IL5_DX (shift of IL_Relay_R2, m, repair: actuate), IL5_DZ (shift of IL_Relay_R2, m, repair: actuate), IL6_TILT (tilt of IL_Relay_R3, rad, repair: actuate), IL6_DX (shift of IL_Relay_R3, m, repair: actuate), IL6_DZ (shift of IL_Relay_R3, m, repair: actuate), VESSEL_EXPANSION (drift of IL_Vessel, frac, repair: reset), VESSEL_ROTATION (rotation of IL_Vessel, rad, repair: reset), IF_DX (shift of SV_IF_Aperture, m, repair: actuate), IF_DZ (shift of SV_IF_Aperture, m, repair: actuate), RET_DX (shift of RS_Reticle, m, repair: actuate), RET_TILT (tilt of RS_Reticle, rad, repair: actuate), COL_R (radius of SV_Collector_Mirror, m, repair: replace), C0_DR (radius of IL_Condenser_C0, m, repair: replace), SENSOR_ANGLE (sensor of SENSOR_angle, rad, repair: recalibrate), SENSOR_LAT3 (sensor of SENSOR_lat3, m, repair: recalibrate), SENSOR_LAT4 (sensor of SENSOR_lat4, m, repair: recalibrate), SENSOR_LAT5 (sensor of SENSOR_lat5, m, repair: recalibrate).

Which faults are present, and with what magnitude?  Give one object per fault with the class id and the magnitude in the units of the class; an empty array means that the machine is healthy.  The diagnosis is applied as a repair (actuate: the actuator moves by minus the magnitude; recalibrate: the sensor bias is removed; reset or replace: the fault is removed) and scored as 0.6 x the share of the fault's signature that the repair removes + 0.4 x the root cause (the right class 1.0, the right element with the wrong class 0.5).

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "faults": [
    {
      "class": "<string>",
      "magnitude": "<number>"
    }
  ]
}
```

- `faults` is a JSON array of objects with `class` and `magnitude`; an empty array means no fault.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
