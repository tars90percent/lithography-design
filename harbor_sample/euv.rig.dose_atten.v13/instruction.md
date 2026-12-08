# Bring the dose monitor into range

## Rig card: Dose monitor with a neutral-density filter

Rig id: `rig-dose-atten-13`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card.

### Hardware

A photodiode with a responsivity of 0.05 A/W, a transimpedance amplifier of 2890000.0 V/A and a wheel of neutral-density filters (optical density 0 to 4).

### Software

The filter wheel takes the optical density of the filter in the beam.

### Environment

Dark enclosure at 20 degC.

### Calibration

The photodiode and the amplifier were calibrated together with a reference photodiode.

### State of the rig

The beam carries 0.000282 W on the detector.

### Procedure

1. Set optical_density.  2. Read the amplifier output.

### Response of the rig

The output voltage is power x 10^(-optical density) x responsivity x gain.

### Measurement uncertainty

Amplifier noise 5 mV; the emulator is exact.

### Acceptance

The output voltage lies between 0.5 V and 4.5 V (the linear range of the amplifier).

### Safety

The optical density must lie between 0 and 4.

### Data format

answer.json: {"config": {"optical_density": <number>}}

Choose the filter so that the amplifier output is inside its linear range.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "optical_density": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
