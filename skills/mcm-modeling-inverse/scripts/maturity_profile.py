"""Age-dependent gains with a normalized finite limiting response.

The independent variable has to be positive. t0 and time are in the same
unit.  Only positive response curves with a zero early limit are covered.
The level budget determines sensitivity, not frequentist coverage.
"""
from numbers import Real
import numpy as np

if __package__:
    from .profile_calibration import profile_calibration, _vector, _bounds
else:
    from profile_calibration import profile_calibration, _vector, _bounds


def _clock(t, reference, exponent):
    # exp(1-(t0/t)**q) is strictly monotone until floating-point saturation.
    # Fall back to explicit rescaling rather than collapse distinct ages.
    with np.errstate(over="raise", divide="raise", under="ignore", invalid="raise"):
        try:
            ans = np.exp(-np.expm1(exponent * (np.log(reference) - np.log(t))))
        except FloatingPointError as exc:
            raise ValueError("Rescale times or revise the shape range") from exc
    if np.any(ans <= 0) or np.any(~np.isfinite(ans)) or len(np.unique(ans)) != len(np.unique(t)):
        raise ValueError("Time transformation lost support. Check the span and units")
    return ans


def maturity_profile(
    time, response, query, *, reference, exponent, shape_bounds, amplitude_bounds, budget, grid_points=161
):
    """Fit b*exp(k*(1-(t0/t)**q)) on original units with q, t0 fixed in advance.

    One independent series per call. Summarize replicates by arithmetic mean
    at each exact age, then give each age equal weight. Parameters are b
    (response at reference) and k. No pooling, unit conversion, model selection
    or uncertainty about q is implicit. Distinct positive ages are required.
    """
    t = _vector(time, "time")
    y = _vector(response, "response")
    z = _vector(query, "query")
    bl = _bounds(amplitude_bounds, "amplitude")
    kl = _bounds(shape_bounds, "shape")
    if any(
        isinstance(v, (bool, np.bool_)) or not isinstance(v, Real) or not np.isfinite(v) or v <= 0
        for v in (reference, exponent)
    ):
        raise ValueError("Use a positive reference age and a fixed positive exponent")
    if (len(t) != len(y) or min(t) <= 0 or min(z) <= 0 or min(y) < 0
            or bl[0] < 0 or bl[0] >= bl[1] or kl[0] <= 0 or kl[0] >= kl[1]):
        raise ValueError("Check the paired measurements, positive ages and free parameter bounds")
    age, idx, counts = np.unique(t, return_inverse=True, return_counts=True)
    if len(age) < 2:
        raise ValueError("Replicate measurements cannot identify a second parameter")
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        try:
            means = np.bincount(idx, weights=y / counts[idx])  # equal weight per age
            # Validate the complete clock to catch distinct training and query times
            # that become identical only after the transformation.
            c = _clock(np.r_[age, z], float(reference), float(exponent))
            u = profile_calibration(
                c[:len(age)], means, "power", kl, (0., 0.), bl,
                sigma=np.ones(len(age)), budget=budget, x_new=c[len(age):], grid_points=grid_points,
            )
            b, k = u["parameters"][1:]
            limit = float(b * np.exp(k))
            base = np.full(len(z), means[-1])
            support = (z < age[0]) | (z > age[-1])
            extra = np.abs(u["predictions"] - base)
            if not np.isfinite(limit) or not np.all(np.isfinite(extra)):
                raise ValueError("Nonfinite response. Inspect parameter bounds")
        except FloatingPointError as exc:
            raise ValueError("Rescale response or narrow the shape range") from exc
    flags = list(u["flags"])
    if u["dof"] == 0:
        flags.append("NO_RESIDUAL_DF")
    if np.any(support):
        flags.append("OUTSIDE_OBSERVED_AGE")
    return dict(
        ages=age, means=means, replicates=counts, parameters=np.array([b, k]),
        reference=float(reference), exponent=float(exponent), limiting_response=limit,
        fitted=u["fitted"], rss=u["rss"], rank=u["rank"], dof=u["dof"],
        scaled_condition=u["scaled_condition"], shape_components=u["shape_components"],
        predictions=u["predictions"], lower=u["lower"], upper=u["upper"], outside=support,
        last_observed=base, deviation_from_last=extra,
        flags=flags, status="LIMITED" if flags else "INTERIOR",
    )
