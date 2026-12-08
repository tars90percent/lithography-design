# Sensors that show SENSOR_ANGLE

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The illuminator optical-path model and its twelve sensors are in euvds.gym.plant.  One fault is present: class `SENSOR_ANGLE` (sensor of SENSOR_angle) with a magnitude of 1.713e-05 rad; every other parameter is nominal and the sensors are noise-free.  Which of the twelve sensors change by more than 1.0 times the noise of a difference reading (the sensor noise times the square root of two)?  Give the sensor names.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "channels": [
    "<string>",
    "..."
  ]
}
```

- `channels` is a JSON array of strings.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
