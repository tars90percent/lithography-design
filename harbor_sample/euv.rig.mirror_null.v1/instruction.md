# Null the beam on the detector

## Rig card: Tip-tilt mirror and position detector

Rig id: `rig-mirror-null-1`.  Mode: emulated: no physical rig is connected, the measurement is computed from the response described in this card.

### Hardware

A two-axis piezo tip-tilt mirror (range +-1000 urad, resolution 0.1 urad) and a position-sensitive detector 0.97 m downstream of the mirror.

### Software

The mirror controller takes the two tilt setpoints over a serial link.

### Environment

Optical table, 20 degC, ambient air.

### Calibration

The detector reads 0 um when the beam hits its centre with both tilts at 0 urad.

### State of the rig

The beam is off-centre by a fixed but unknown offset that the tilts have to cancel: the detector reads 0 um when tilt_x = -287.0 urad and tilt_y = -133.9 urad.

### Procedure

1. Set tilt_x_urad and tilt_y_urad.  2. The rig settles and the detector is read.

### Response of the rig

offset_x = distance x (tilt_x - -287.0) and offset_y = distance x (tilt_y - -133.9), with the distance in m and the tilts in urad; the reported offset is the distance of the spot from the detector centre in um.

### Measurement uncertainty

Detector noise 0.2 um; the emulator is noise-free.

### Acceptance

The offset is at most 1.0 um.

### Safety

Both tilts must lie between -1000 and 1000 urad.

### Data format

answer.json: {"config": {"tilt_x_urad": <number>, "tilt_y_urad": <number>}}

Set the two tilts so that the beam hits the centre of the detector.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "config": {
    "tilt_x_urad": "<number>",
    "tilt_y_urad": "<number>"
  }
}
```

- The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.
- A setting outside the range stated in the card is rejected and scores 0.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
