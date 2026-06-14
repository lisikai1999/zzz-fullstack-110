"""Pressure management API routes."""
from flask import Blueprint, request, jsonify
from api.routes_network import get_current_network
from pressure_management.scenarios import ScenarioRunner, compute_leakage_metrics

bp = Blueprint('pressure', __name__, url_prefix='/api/pressure')


@bp.route('/scenario', methods=['POST'])
def run_scenario():
    """Run a single pressure management scenario."""
    network = get_current_network()
    data = request.get_json() or {}

    valve_settings = data.get("valve_settings", {})
    pump_speeds = data.get("pump_speeds", {})
    alpha = data.get("alpha", 1.0)

    runner = ScenarioRunner(network)
    result = runner.run_scenario(valve_settings, pump_speeds, alpha)

    return jsonify(result.to_dict())


@bp.route('/compare', methods=['POST'])
def compare_scenarios():
    """Compare multiple pressure management scenarios."""
    network = get_current_network()
    data = request.get_json() or {}

    scenarios = data.get("scenarios", [])
    if not scenarios:
        return jsonify({"error": "No scenarios provided"}), 400

    runner = ScenarioRunner(network)
    results = runner.compare_scenarios(scenarios)

    base_result = runner.get_base_result()
    base_pressures = {
        nid: node_data["pressure"] for nid, node_data in base_result.nodes.items()
        if node_data["type"] == "junction"
    }

    base_leak_vol, base_leak_rate, base_supply, base_per_node = compute_leakage_metrics(
        base_pressures, network
    )

    return jsonify({
        "baseline": {
            "pressures": base_pressures,
            "avg_pressure": round(
                sum(base_pressures.values()) / len(base_pressures), 4
            ) if base_pressures else 0,
            "leakage_volume_m3h": round(base_leak_vol, 3),
            "leakage_rate_pct": round(base_leak_rate, 2),
            "total_supply_m3h": round(base_supply, 3)
        },
        "scenarios": results
    })
