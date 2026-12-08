# Which rule explains this?

Which design rule explains the following observation?

> Resolution of an optical lithography exposure

- A. A continuous time-invariant linear state-space model is observable when the matrix built from the output matrix and its products with the state matrix has full rank, which means that every state can be inferred from the measured outputs.
- B. A diffusion barrier must be placed between the ruthenium capping layer and the top silicon layer of the multilayer, because ruthenium and silicon diffuse into each other and form a silicide.
- C. The allowed vibration of a scanning stage has to be derived from the imaging result, because for 13 nm lines a change of the mean square displacement from 2 nm to 3 nm already causes a critical dimension variation of about 1 nm.
- D. The minimum printable pitch of an optical lithography exposure follows the Rayleigh criterion, so the pitch is proportional to the wavelength divided by the numerical aperture.

## Answer format

Write your answer as a JSON object to `/workspace/answer.json`:

```json
{
  "choice": "<A|B|C|D>"
}
```

- `choice` is the letter of the option you choose.

The file must contain that object and nothing else.  A missing or unreadable file scores 0.
