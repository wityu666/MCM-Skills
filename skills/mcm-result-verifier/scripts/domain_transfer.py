"""Audit cross-domain transfers without averaging losses in incompatible units.

Each row describes one preregistered outcome at one common horizon.
Supply columns [path MAE, last-block MAE, endpoint MAE] in original units.
This diagnostic cannot promote a model or choose next year's predictions.
"""

from collections.abc import Mapping, Set
from numbers import Real
import numpy as np


def _matrix(values, name):
    if isinstance(values, (str, bytes, Mapping, Set)):
        raise ValueError(f"Expected ordered rows for {name}")
    a = np.asarray(values, dtype=object)
    if a.ndim != 2 or not a.shape[0] or a.shape[1] != 3:
        raise ValueError(f"Expected one row of three errors per domain in {name}")
    if any(not isinstance(x, Real) or isinstance(x, (bool, np.bool_)) for x in a.flat):
        raise ValueError(
            f"Use real measurements, with NaN only for unavailable rows in {name}"
        )
    v = np.asarray(values, dtype=float)
    if np.isinf(v).any() or (v < 0).any():
        raise ValueError(f"Invalid absolute loss in {name}")
    return v


def _ids(keys):
    if isinstance(keys, (str, bytes, Set, Mapping)):
        raise ValueError("Supply an ordered, unique list of domain identifiers")
    try:
        labels = list(keys)
    except TypeError as exc:
        raise ValueError("Supply domain identifiers") from exc
    if (
        not labels
        or any(
            not isinstance(k, str)
            or not k.strip()
            or k != k.strip()
            or not k.isprintable()
            for k in labels
        )
        or len(set(labels)) != len(labels)
    ):
        raise ValueError("Use nonempty, distinct domain identifiers without padding")
    return labels


def _analysis(loss, ref, valid, allowed):
    equal = (loss == ref) & valid[:, None]
    worse = (loss > ref) & valid[:, None]
    impossible = (ref == 0.0) & worse
    relative = np.full_like(loss, np.nan)
    supported = (ref > 0.0) & valid[:, None]
    with np.errstate(over="ignore", invalid="ignore"):
        np.divide(loss, ref, out=relative, where=supported)
    if not np.isfinite(relative[supported]).all():
        raise ValueError(
            "Relative loss exceeds numeric range. Rescale or inspect the data."
        )
    complete = valid & np.all(supported, axis=1)
    full = bool(np.all(complete))
    if not np.any(valid):
        status = "NO_DATA"
    elif np.any(impossible):
        status = "ZERO_REFERENCE_LOSS"
    elif np.any(relative > 1.0 + allowed):
        status = "EXCESS"
    elif not np.all(valid):
        status = "INCOMPLETE"
    elif not full:
        status = "ZERO_TIE"
    else:
        status = "WITHIN_LIMIT"
    beyond = impossible | (relative > 1.0 + allowed)
    over = np.full(len(loss), np.nan)
    over[complete] = np.max(relative[complete], axis=1)
    if complete.any():
        r = relative[complete]
        scale = np.max(r, axis=0)
        means = (
            np.mean(np.divide(r, scale, out=np.zeros_like(r), where=scale > 0), axis=0)
            * scale
        )
    else:
        means = np.full(3, np.nan)
    return dict(
        ratio=relative,
        complete=complete,
        ratio_domains=int(complete.sum()),
        max_ratio=over,
        equal=equal,
        worse=worse,
        zero_loss=impossible,
        zero_tie=((ref == 0.0) & equal),
        exceeds=beyond,
        observed_mean=means,
        worst_observed=float(np.max(over[complete])) if complete.any() else None,
        all_observed=bool(np.all(valid)),
        complete_comparison=full,
        within_limit=bool(full and not np.any(beyond)),
        status=status,
    )


def domain_transfer(domains, candidate, references, *, tolerance=0.0):
    """Return per-domain changes vs the first and best observed references.

    Every named reference must have the same rows and the same cells.
    Mark an unavailable domain with three NaN in every input. Zero reference
    losses never enter a ratio. observed_mean reports only domains having
    all three ratios. A zero-to-positive change is always a failure.
    tolerance is the maximum allowed fraction above a positive reference.
    No horizon mixing, method-specific deletion or label imputation.
    """
    labels = _ids(domains)
    if (
        not isinstance(references, (list, tuple))
        or len(references) < 2
        or isinstance(tolerance, (bool, np.bool_))
        or not isinstance(tolerance, Real)
        or not np.isfinite(tolerance)
        or tolerance < 0
    ):
        raise ValueError(
            "Use two or more reference matrices and a nonnegative tolerance"
        )
    loss = _matrix(candidate, "candidate")
    refs = [_matrix(v, "reference") for v in references]
    if len(labels) != len(loss) or any(v.shape != loss.shape for v in refs):
        raise ValueError(
            "Supply every enrolled domain for every method in the same order"
        )
    absent = np.isnan(loss).all(axis=1)
    if any(np.any(np.isnan(v) != absent[:, None]) for v in [loss, *refs]):
        raise ValueError(
            "Represent whole unscoreable domains identically for every method"
        )
    best = np.min(np.stack(refs), axis=0)
    valid = ~absent
    return dict(
        domains=labels,
        scored=int(valid.sum()),
        planned=len(labels),
        valid=valid,
        references=len(refs),
        tolerance=float(tolerance),
        best_observed=best,
        primary=_analysis(loss, refs[0], valid, float(tolerance)),
        strongest=_analysis(loss, best, valid, float(tolerance)),
    )
