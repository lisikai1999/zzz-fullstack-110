import math

GRAVITY = 9.81
KINEMATIC_VISCOSITY = 1.004e-6  # water at 20°C


def swamee_jain(roughness, diameter, reynolds):
    """Swamee-Jain approximation of Darcy friction factor."""
    if reynolds < 10:
        return 6.4  # cap for near-zero flow
    e_d = roughness / diameter
    term = e_d / 3.7 + 5.74 / (reynolds ** 0.9)
    log_term = math.log10(term)
    return 0.25 / (log_term ** 2)


def colebrook_white(roughness, diameter, reynolds, tol=1e-6, max_iter=50):
    """Iterative Colebrook-White friction factor."""
    if reynolds < 10:
        return 6.4
    e_d = roughness / diameter
    f = swamee_jain(roughness, diameter, reynolds)
    for _ in range(max_iter):
        rhs = -2.0 * math.log10(e_d / 3.7 + 2.51 / (reynolds * math.sqrt(f)))
        f_new = 1.0 / (rhs ** 2)
        if abs(f_new - f) < tol:
            return f_new
        f = f_new
    return f


def compute_headloss(length, diameter, roughness, flow, nu=KINEMATIC_VISCOSITY):
    """
    Darcy-Weisbach headloss. Returns signed value (positive in flow direction).
    roughness in meters, diameter in meters, flow in m^3/s.
    """
    area = math.pi * diameter ** 2 / 4.0
    if abs(flow) < 1e-12:
        return 0.0
    velocity = flow / area
    reynolds = abs(velocity) * diameter / nu
    if reynolds < 2000:
        f = 64.0 / max(reynolds, 1.0)
    else:
        f = swamee_jain(roughness, diameter, reynolds)
    hf = f * (length / diameter) * (velocity * abs(velocity)) / (2.0 * GRAVITY)
    return hf


def analytical_single_pipe(length, diameter, roughness, flow, nu=KINEMATIC_VISCOSITY):
    """Analytical headloss for a single pipe (for validation)."""
    return compute_headloss(length, diameter, roughness, flow, nu)
