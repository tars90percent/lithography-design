# Set the droplet diameter

## Rig card: Tin droplet generator

Rig id: `rig-droplet-31`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card.

### Hardware

A capillary nozzle fed with molten tin by a pressure controller (0 to 5 mm3/s) and driven by a piezo amplifier (1 to 100 kHz); a high-speed camera images the droplets.

### Software

The generator takes the flow setpoint and the drive frequency.

### Environment

The nozzle is at 260 degC in a vacuum chamber.

### Calibration

The camera scale is calibrated with a reticle; the droplet diameter is the mean of the images of one hundred droplets.

### State of the rig

The nozzle is running; the droplet diameter has to be 32.6 um.

### Procedure

1. Set flow_mm3_s and freq_kHz.  2. Wait for the jet to stabilise.  3. The camera measures the droplet diameter.

### Response of the rig

The jet breaks into droplets of one droplet per cycle: the droplet volume is the flow divided by the frequency, so the diameter is (6 x flow / (pi x frequency)) to the power one third.

### Measurement uncertainty

Camera uncertainty 0.3 um; the emulator is exact.

### Acceptance

The relative diameter error is at most 2 %.

### Safety

The flow must be above 0 and at most 5 mm3/s; the frequency must lie between 1 and 100 kHz.

### Data format

answer.json: {"config": {"flow_mm3_s": <number>, "freq_kHz": <number>}}

Set the flow and the drive frequency so that the droplet diameter is on target.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "flow_mm3_s": "<number>",
    "freq_kHz": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
