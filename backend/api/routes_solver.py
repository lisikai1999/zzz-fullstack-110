"""Solver API routes."""
from flask import Blueprint, request, jsonify
from solver.hardy_cross import HardyCrossSolver
from solver.darcy_weisbach import analytical_single_pipe, compute_headloss
from solver.network import Node, Pipe, Network
from api.routes_network import get_current_network
from pressure_management.scenarios import compute_leakage_metrics

bp = Blueprint('solver', __name__, url_prefix='/api')


@bp.route('/solve', methods=['POST'])
def solve_network():
    """Solve current network hydraulics via Hardy-Cross."""
    network = get_current_network()
    data = request.get_json() or {}

    tolerance = data.get("tolerance", 1e-4)
    max_iterations = data.get("max_iterations", 100)

    solve_net = network.deepcopy()
    solver = HardyCrossSolver(solve_net, tolerance, max_iterations)
    result = solver.solve()

    # Compute leakage metrics
    junction_pressures = {
        nid: node_data["pressure"] for nid, node_data in result.nodes.items()
        if node_data["type"] == "junction"
    }
    leak_vol_m3h, leak_rate_pct, supply_m3h, per_node_leak = compute_leakage_metrics(
        junction_pressures, network
    )

    total_demand_m3h = sum(
        n.demand for n in network.nodes.values() if n.type == "junction"
    ) * 3600

    return jsonify({
        "nodes": result.nodes,
        "pipes": result.pipes,
        "iterations": result.iterations,
        "converged": result.converged,
        "max_residual": result.max_residual,
        "leakage": {
            "leakage_volume_m3h": round(leak_vol_m3h, 3),
            "leakage_rate_pct": round(leak_rate_pct, 2),
            "total_supply_m3h": round(supply_m3h, 3),
            "total_demand_m3h": round(total_demand_m3h, 3),
            "per_node_m3h": {k: round(v, 4) for k, v in per_node_leak.items()}
        }
    })


@bp.route('/validate', methods=['GET'])
def validate_solver():
    """
    Validate solver against single-pipe Darcy-Weisbach analytical solution.
    Must achieve <2% deviation.
    """
    length = 1000.0
    diameter = 0.3
    roughness = 0.00026
    flow = 0.05

    hf_analytical = analytical_single_pipe(length, diameter, roughness, flow)

    network = Network()
    network.add_node(Node(id="R1", type="reservoir", elevation=0, head=100.0,
                          coordinates=(0, 0)))
    network.add_node(Node(id="J1", type="junction", elevation=0, demand=flow,
                          coordinates=(0, 1)))
    network.add_pipe(Pipe(id="P1", start_node="R1", end_node="J1",
                          length=length, diameter=diameter, roughness=roughness))

    solver = HardyCrossSolver(network, tolerance=1e-6, max_iterations=50)
    result = solver.solve()

    hf_solver = 100.0 - result.nodes["J1"]["head"]

    deviation_pct = abs(hf_solver - hf_analytical) / abs(hf_analytical) * 100 if hf_analytical != 0 else 0

    return jsonify({
        "analytical_headloss": round(hf_analytical, 6),
        "solver_headloss": round(hf_solver, 6),
        "deviation_pct": round(deviation_pct, 4),
        "pass": deviation_pct < 2.0,
        "parameters": {
            "length_m": length,
            "diameter_m": diameter,
            "roughness_m": roughness,
            "flow_m3s": flow
        }
    })
