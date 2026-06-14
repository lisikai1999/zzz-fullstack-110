import numpy as np


def evaluate_pump_head(pump, flow):
    """
    Evaluate pump head at given flow using quadratic interpolation of pump curve.
    Pump curve: list of (Q, H) points. H = a - b*Q^2 fit.
    Speed scaling: H_actual = speed^2 * H(Q/speed)
    """
    if not pump.curve:
        return 0.0

    q_adjusted = abs(flow) / max(pump.speed, 0.01)

    qs = np.array([p[0] for p in pump.curve])
    hs = np.array([p[1] for p in pump.curve])

    if len(pump.curve) >= 3:
        coeffs = np.polyfit(qs, hs, 2)
        h = np.polyval(coeffs, q_adjusted)
    elif len(pump.curve) == 2:
        coeffs = np.polyfit(qs, hs, 1)
        h = np.polyval(coeffs, q_adjusted)
    else:
        h = hs[0]

    h = max(h, 0.0) * pump.speed ** 2
    return h


def evaluate_pump_derivative(pump, flow):
    """dH/dQ for pump (used in Hardy-Cross denominator)."""
    if not pump.curve:
        return 0.0

    q_adjusted = abs(flow) / max(pump.speed, 0.01)
    qs = np.array([p[0] for p in pump.curve])
    hs = np.array([p[1] for p in pump.curve])

    if len(pump.curve) >= 3:
        coeffs = np.polyfit(qs, hs, 2)
        deriv_coeffs = np.polyder(coeffs)
        dh_dq = np.polyval(deriv_coeffs, q_adjusted)
    elif len(pump.curve) == 2:
        dh_dq = (hs[1] - hs[0]) / (qs[1] - qs[0]) if qs[1] != qs[0] else 0.0
    else:
        dh_dq = 0.0

    return dh_dq * pump.speed


def evaluate_prv_status(prv, upstream_head, downstream_head, flow):
    """
    Determine PRV status:
    - CLOSED if flow is reversed
    - OPEN if upstream head insufficient to maintain setting
    - ACTIVE if upstream head > setting (controls downstream)
    """
    if flow < -1e-10:
        return "closed"
    if upstream_head < prv.setting:
        return "open"
    return "active"
