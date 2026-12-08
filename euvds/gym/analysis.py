"""Numbers that describe the gym itself: how separable the fault classes are, how much each
fault shows in each sensor, and the size of the budget closure problem."""
import numpy as np

from euvds.gym.plant import CH_NAMES, CLASS, DIFF_SIGMA, FAULT_CLASSES, SIGNATURE, SIGNATURE_N


def pairwise_separability(classes=FAULT_CLASSES, typical=False):
    """d[i, j] = distance, in noise sigmas of a difference reading, between the signature of
    class i at its smallest (or typical) magnitude and the best fit by class j (the magnitude
    of j is free).  A class is separable from another when the smallest of d[i, j] and
    d[j, i] is several sigmas."""
    S = np.array([SIGNATURE_N[c.id] for c in classes])
    lo = np.array([c.typical() if typical else abs(c.lo) for c in classes])
    X = S * lo[:, None]
    nrm = np.einsum("ij,ij->i", S, S)
    proj = X @ S.T
    d2 = np.einsum("ij,ij->i", X, X)[:, None] - proj ** 2 / np.maximum(nrm, 1e-300)[None, :]
    d = np.sqrt(np.maximum(d2, 0.0))
    np.fill_diagonal(d, np.inf)
    return d


def weakest_pairs(n=8, classes=FAULT_CLASSES, typical=False):
    """The n closest pairs of classes: (sigma, class i, class j, d[i, j], d[j, i])."""
    d = pairwise_separability(classes, typical)
    pairs = []
    for i in range(len(classes)):
        for j in range(i + 1, len(classes)):
            pairs.append((min(d[i, j], d[j, i]), classes[i].id, classes[j].id, float(d[i, j]), float(d[j, i])))
    pairs.sort()
    return pairs[:n]


def fault_table(classes=FAULT_CLASSES):
    """Per class: the size of its signature at the smallest magnitude, in noise sigmas of a
    difference reading, and in which channels it shows."""
    rows = []
    for c in classes:
        s = SIGNATURE_N[c.id] * abs(c.lo)
        rows.append({"id": c.id, "element": c.element, "kind": c.kind, "known": c.known, "repair": c.repair,
                     "lo": c.lo, "hi": c.hi, "units": c.units, "snr_min": float(np.linalg.norm(s)),
                     "snr_typical": float(np.linalg.norm(SIGNATURE_N[c.id] * c.typical())),
                     "channels": [CH_NAMES[i] for i in np.argsort(-np.abs(s))[:3] if abs(s[i]) > 1.0],
                     "knowledge": list(c.knowledge)})
    return rows
