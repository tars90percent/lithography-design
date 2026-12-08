# Trim the block temperature

## Rig card: Heated mirror block

Rig id: `rig-heater-trim-28`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card.

### Hardware

A mirror block on a three-point mount with a resistive heater (0 to 20 W) and a platinum resistance thermometer (resolution 0.01 K).

### Software

The heater controller takes the power setpoint; the thermometer is read after the settling time.

### Environment

Chilled-water loop at 20.00 degC; still air.

### Calibration

With the heater off the block reads 20.00 degC.

### State of the rig

The block starts at 20.00 degC and has to be held at 23.61 degC.

### Procedure

1. Set heater_W.  2. Wait 1642.0 s.  3. Read the thermometer.

### Response of the rig

The temperature rise after the settling time is heater_W x 0.57 K/W x (1 - exp(-1642.0 / 461.0)); the reported value is the absolute difference between the reading and 23.61 degC.

### Measurement uncertainty

Thermometer noise 0.01 K; the emulator is noise-free.

### Acceptance

The temperature error is at most 0.05 K.

### Safety

The heater power must lie between 0 and 20 W.

### Data format

answer.json: {"config": {"heater_W": <number>}}

Set the heater power so that the block reaches its target temperature.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "heater_W": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
