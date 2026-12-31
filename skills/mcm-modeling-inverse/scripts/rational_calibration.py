"""Fit a one-input cubic-over-cubic response. Diagnostic reference, not a physical law.

The denominator constant is fixed to one. Starts, support limits and weights
must be independent of validation responses. Fit reduced and joint coordinates
separately. Never cross a real pole to report a forecast.
"""

from numbers import Real
import numpy as np
from scipy.optimize import least_squares

if __package__:
    from .profile_calibration import _vector
else:
    from profile_calibration import _vector


def _basis(x):
    return np.column_stack((np.ones(len(x)), x, x * x, x * x * x))


def _margin(coeff, lo, hi):
    # A cubic's range on a closed interval comes from the ends and up to
    # two stationary points. Verify positive separation relative to term size.
    roots = np.roots([3 * coeff[2], 2 * coeff[1], coeff[0]])
    interior = [float(r.real) for r in roots if abs(r.imag) <= 1.0e-10 and lo < r.real < hi]
    nodes = np.asarray([lo, hi, *interior], dtype=float)
    terms = _basis(nodes)[:, 1:] * coeff
    values = 1 + terms.sum(1)
    if not np.isfinite(terms).all() or not np.isfinite(values).all():
        raise ValueError("Rescale the denominator")
    scale = 1 + np.max(np.sum(abs(terms), axis=1))
    separation = max(0.0, float(min(values)), float(-max(values)))
    return separation / scale


def support_gaps(x, query, *, multiple=4):
    """Identify extrapolation and queries in unusually wide in-range holes.

    Compare gaps with global median spacing and neighboring spacings.
    The threshold is a diagnostic convention. An unchanged independent
    variable supplies replicates, never a new abscissa.
    """
    u = np.unique(_vector(x, "x"))
    z = _vector(query, "query", allow_empty=True)
    if (
        isinstance(multiple, (bool, np.bool_))
        or not isinstance(multiple, Real)
        or not np.isfinite(multiple)
        or multiple < 1.0
    ):
        raise ValueError("Specify a finite spacing factor of at least one")
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        try:
            d = np.diff(u)
            med = float(np.median(d)) if len(d) else None
            index = np.searchsorted(u, z)
            outside = (z < u[0]) | (z > u[-1])
            exact = np.isin(z, u)
            gap = np.zeros(len(z))
            internal = ~outside & ~exact
            gap[internal] = d[index[internal] - 1]
            # In a nonuniform design the global spacing can hide a hole
            # near a rapidly sampled peak. Also compare up to two intervals
            # on EACH side, without using target intensities.
            neighborhood = np.full(len(z), np.nan)
            for j in np.flatnonzero(internal):
                k = index[j] - 1
                neighbors = np.r_[d[max(0, k - 2) : k], d[k + 1 : k + 3]]
                if len(neighbors) >= 2:
                    neighborhood[j] = float(np.median(neighbors))
            global_gap = gap / med > multiple if med is not None else np.zeros(len(z), bool)
            local_gap = gap / neighborhood > multiple
            flagged = global_gap | local_gap
            return dict(
                distinct=len(u),
                min=float(u[0]),
                max=float(u[-1]),
                typical=med,
                largest=float(max(d)) if len(d) else None,
                exact=exact,
                outside=outside,
                spacing=gap,
                wide=flagged,
                global_gap=global_gap,
                local_gap=local_gap,
                local_typical=neighborhood,
                multiple=float(multiple),
            )
        except FloatingPointError as exc:
            raise ValueError("Change the unit of the independent variable") from exc


def rational_calibration(x, y, starts, *, sigma, x_new=(), margin=1.0e-8, grid_factor=4):
    """Fit y = (a0+a1*x+a2*x²+a3*x³)/(1+b1*x+b2*x²+b3*x³).

    starts is a nonempty row matrix of original-scale parameter vectors.
    Scales sigma are positive relative observation standard deviations.
    Report Gauss-Newton standard errors only for locally full-rank fits
    with positive degrees of freedom. These errors assume independent
    observations with correctly specified relative weights and response.
    Return no predictions if a pole threatens the combined interval.
    The x_new vector never affects the selected fit or input scaling.
    """
    x = _vector(x, "x")
    y = _vector(y, "y")
    s = _vector(sigma, "sigma")
    z = _vector(x_new, "x_new", allow_empty=True)
    initial = np.asarray(starts)
    if (
        initial.ndim != 2
        or not len(initial)
        or initial.shape[1] != 7
        or initial.dtype.kind not in "iuf"
        or not np.isfinite(initial).all()
        or any(isinstance(v, (bool, np.bool_)) for v in np.asarray(starts, dtype=object).flat)
    ):
        raise ValueError("Each row must contain seven finite starting values")
    if (
        len(x) != len(y)
        or len(s) != len(x)
        or np.any(s <= 0)
        or len(np.unique(x)) < 7
        or isinstance(margin, (bool, np.bool_))
        or not isinstance(margin, Real)
        or not np.isfinite(margin)
        or not 0 < margin < 1.0
    ):
        raise ValueError("Check support, relative errors and the pole guard")
    scale = float(max(abs(x)))
    support = support_gaps(x, z, multiple=grid_factor)
    with np.errstate(over="raise", invalid="raise", divide="raise", under="ignore"):
        try:
            M = _basis(x / scale)
            V = M[:, 1:]
            powers = np.array([0, 1, 2, 3, 1, 2, 3])
            units = np.power(scale, powers)
            if np.any(units == 0) or not np.isfinite(units).all():
                raise ValueError("Scale the predictor to avoid over/underflow")

            def reduced(d):
                A = M / ((1.0 + V @ d) * s)[:, None]
                p, _, rk, _ = np.linalg.lstsq(A, y / s, rcond=None)
                if rk < 4:
                    raise ValueError("Rank deficient numerator")
                return np.r_[p, d]

            def model(p):
                den = 1.0 + V @ p[4:]
                f = (M @ p[:4]) / den
                J = np.column_stack((M, -f[:, None] * V)) / (den * s)[:, None]
                return f, J

            def joint(p):
                return (model(p)[0] - y) / s

            attempts = []
            qualified = []
            for j, point in enumerate(initial.astype(float)):
                for method in ("joint", "profiled"):
                    report = dict(start=j, method=method, eligible=False)
                    attempts.append(report)
                    try:
                        v = point * units
                        law = (lambda d: joint(reduced(d))) if method == "profiled" else joint
                        init = v[4:] if method == "profiled" else v
                        deriv = "3-point" if method == "profiled" else lambda b: model(b)[1]
                        fit = least_squares(
                            law,
                            init,
                            jac=deriv,
                            x_scale="jac",
                            max_nfev=1800,
                            ftol=1.0e-14,
                            xtol=1.0e-14,
                            gtol=1.0e-14,
                        )
                        p = reduced(fit.x) if method == "profiled" else fit.x
                        rss = float(np.sum(joint(p) ** 2))
                        clear = _margin(p[4:], float(min(x) / scale), float(max(x) / scale))
                        report.update(
                            code=int(fit.status),
                            calls=int(fit.nfev),
                            rss=rss,
                            train_margin=clear,
                            eligible=bool(fit.success and clear > margin),
                        )
                        if report["eligible"]:
                            qualified.append((rss, p.copy(), len(attempts) - 1))
                    except (ValueError, FloatingPointError, OverflowError, np.linalg.LinAlgError):
                        report.update(code=-1)
            if not qualified:
                return dict(
                    status="NO_ADMISSIBLE_FIT",
                    attempts=attempts,
                    parameters=None,
                    predictions=None,
                    support=support,
                )
            loss, p, j = min(qualified, key=lambda q: q[0])
            fit, J = model(p)
            params = p / units
            lengths = np.linalg.norm(J, axis=0)
            norm = np.where(lengths > 0, lengths, 1.0)
            _, sing, vt = np.linalg.svd(J / norm, full_matrices=False)
            rank = int(np.sum(sing > sing[0] * max(J.shape) * np.finfo(float).eps))
            cond = float(sing[0] / sing[-1]) if rank == 7 else None
            dof = len(x) - 7
            errors = None
            if rank == 7 and dof > 0:
                C = (vt.T / sing) / (norm * units)[:, None]
                errors = np.linalg.norm(C, axis=1) * np.sqrt(loss / dof)
            flags = []
            if rank < 7:
                flags.append("RANK_DEFICIENT")
            if not dof:
                flags.append("NO_RESIDUAL_DF")
            if cond is not None and cond > 1e6:
                flags.append("ILL_CONDITIONED")
            if len({attempts[k]["method"] for _, _, k in qualified}) < 2:
                flags.append("NO_SECOND_FIT")
            if any(v > loss + 1e-7 * max(1.0, loss) for v, _, _ in qualified):
                flags.append("LOCAL_SOLUTIONS")
            if np.any(support["wide"]):
                flags.append("INTERIOR_GAP")
            if np.any(support["outside"]):
                flags.append("EXTRAPOLATION")
            union = np.r_[x, z] / scale
            safe = _margin(p[4:], float(min(union)), float(max(union)))
            prediction = None
            if safe <= margin:
                flags.append("POLE_RISK")
            else:
                new = _basis(z / scale)
                prediction = (new @ p[:4]) / (1 + new[:, 1:] @ p[4:])
            for arr in (fit, errors, params, prediction):
                if arr is not None and not np.isfinite(arr).all():
                    raise ValueError("Nonfinite result")
            return dict(
                status="LIMITED" if flags else "INTERIOR",
                attempts=attempts,
                parameters=params,
                fitted=fit,
                rank=rank,
                selected=j,
                dof=dof,
                rss=loss,
                standard_errors=errors,
                scaled_condition=cond,
                support=support,
                flags=flags,
                predictions=prediction,
                denominator_margin=safe,
                scale=scale,
            )
        except (FloatingPointError, OverflowError, np.linalg.LinAlgError) as exc:
            raise ValueError("Unsafe scale or singular system. Change units or support") from exc
