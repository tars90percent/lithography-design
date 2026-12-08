# Which model limitation of Stages?

Which of the following is a limitation of the workspace model concerning Stages?

- A. Reflection is geometric.  The model has no reflectivity; it only carries the 25 degree design limit on the incidence angle (REQ-044).  The model's mirrors reach 22.54 degrees.  Real reflectivity depends on the angle and on the local bilayer period.
- B. Stage dynamics are not modelled.  Reticle stage errors enter as static offsets and actuator moves are instantaneous, with a finite resolution.  The published figures (REQ-017 to REQ-021) describe servo behaviour the model does not have.
- C. Stochastic faults are not modelled.  Every fault is a static offset or a slow drift, whereas real machines show vibration and pulse-to-pulse dose error (REQ-031, and the stage vibration terms of the overlay budget).
- D. Thermal deformation is one uniform, isotropic expansion about the vessel centre.  Real deformation is non-uniform and time dependent, and the mirrors are heated directly by the beam (FM-006, FM-019).

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "choice": "<A|B|C|D>"
}
```

- `choice` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
