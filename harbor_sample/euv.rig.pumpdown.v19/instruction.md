# Pump the chamber below its target

## Rig card: Vacuum chamber pump-down

Rig id: `rig-pumpdown-19`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card.

### Hardware

A stainless-steel chamber with a turbomolecular pump of nominal speed 455.0 L/s behind a conductance that passes 0.47 of the nominal speed, a gas inlet with a calibrated leak and a cold-cathode gauge.

### Software

The pump controller takes the speed as a fraction of the nominal speed.

### Environment

The chamber is at 20 degC after a bake-out; the walls outgas at a constant rate.

### Calibration

The gauge reads 0 mbar at a perfect vacuum; the leak rate was measured with a calibrated helium leak detector.

### State of the rig

Outgassing 3.58e-05 mbar L/s, leak 2.98e-07 mbar L/s.

### Procedure

1. Set pump_fraction.  2. Wait for the steady state.  3. Read the gauge.

### Response of the rig

The steady-state pressure is (outgassing + leak) divided by (pump speed x pump_fraction x conductance factor), in mbar.

### Measurement uncertainty

Gauge uncertainty 30 %; the emulator is exact.

### Acceptance

The pressure is at most 3.29e-07 mbar.

### Safety

The pump fraction must be above 0 and at most 1.

### Data format

answer.json: {"config": {"pump_fraction": <number>}}

Set the pump speed so that the steady-state pressure is at or below the target.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "pump_fraction": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
