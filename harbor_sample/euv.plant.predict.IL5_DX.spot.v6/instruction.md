# Sensor response to IL5_DX

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The illuminator optical-path model and its twelve sensors are in euvds.gym.plant.  One fault is present: class `IL5_DX`, that is `dx_IL5` is offset by 8.721e-05 m from its nominal value.  Every other parameter is nominal and the sensors are noise-free.  By how much does the sensor `spot` (position of the spot along the reticle) change relative to the nominal layout?  Report the change in um, with its sign.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "value": "<number>"
}
```

- `value` is a number, graded with a relative tolerance of 2 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
