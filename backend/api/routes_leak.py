"""Leak detection API routes."""
from flask import Blueprint, request, jsonify
from api.routes_network import get_current_network
from leak_detection.sensitivity import SensitivityMatrixBuilder
from leak_detection.localization import LeakLocalizer
from leak_detection.simulation import simulate_measured_pressures, get_baseline_pressures

bp = Blueprint('leak', __name__, url_prefix='/api/leak')


@bp.route('/detect', methods=['POST'])
def detect_leaks():
    """
    Run leak detection. If measured_pressures provided, use those.
    Otherwise simulate a leak for demo.
    """
    network = get_current_network()
    data = request.get_json() or {}

    measured_pressures = data.get("measured_pressures")
    leak_node = data.get("leak_node", "J5")
    leak_flow = data.get("leak_flow", 0.015)
    noise_stddev = data.get("noise_stddev", 0.1)

    baseline = get_baseline_pressures(network)

    if not measured_pressures:
        measured_pressures = simulate_measured_pressures(
            network, leak_node, leak_flow, noise_stddev
        )

    junction_ids = [n.id for n in network.nodes.values() if n.type == "junction"]
    builder = SensitivityMatrixBuilder(network, junction_ids, junction_ids)
    S = builder.build()

    localizer = LeakLocalizer(S, junction_ids, junction_ids)
    probabilities = localizer.localize(measured_pressures, baseline)
    top_leaks = localizer.get_top_leaks(probabilities, n=5)

    residuals = {
        nid: round(measured_pressures.get(nid, 0) - baseline.get(nid, 0), 4)
        for nid in junction_ids
    }

    return jsonify({
        "probabilities": {k: round(v, 6) for k, v in probabilities.items()},
        "top_leaks": [{"node": n, "probability": round(p, 4)} for n, p in top_leaks],
        "residuals": residuals,
        "injected_leak": {"node": leak_node, "flow": leak_flow}
            if not data.get("measured_pressures") else None
    })


@bp.route('/simulate', methods=['POST'])
def simulate_leak_endpoint():
    """Simulate measured pressures with an injected leak."""
    network = get_current_network()
    data = request.get_json() or {}

    leak_node = data.get("leak_node", "J5")
    leak_flow = data.get("leak_flow", 0.015)
    noise_stddev = data.get("noise_stddev", 0.1)

    measured = simulate_measured_pressures(network, leak_node, leak_flow, noise_stddev)
    baseline = get_baseline_pressures(network)

    return jsonify({
        "measured_pressures": {k: round(v, 4) for k, v in measured.items()},
        "baseline_pressures": {k: round(v, 4) for k, v in baseline.items()},
        "leak_node": leak_node,
        "leak_flow": leak_flow
    })
