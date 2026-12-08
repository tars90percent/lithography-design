# Separability of IL2_TILT and IL6_DZ

The project is installed at /opt/euvds (package euvds); its modules are importable from there.

The fault classes and their sensor signatures are in euvds.gym.plant, the separability matrix in euvds.gym.analysis.  d[A, B] is the distance, in noise sigmas of a difference reading, between the signature of class A at its smallest magnitude and the best fit by class B (the magnitude of B is free).  What is the smaller of d[`IL2_TILT`, `IL6_DZ`] and d[`IL6_DZ`, `IL2_TILT`]?

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "sigma": "<number>"
}
```

- `sigma` is a number, graded with a relative tolerance of 2 %.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
