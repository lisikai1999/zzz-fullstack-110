"""Network API routes: load/upload network data."""
from flask import Blueprint, request, jsonify
from data.demo_network import create_demo_network, get_demo_network_json
from data.loader import load_network_from_json, validate_network_json

bp = Blueprint('network', __name__, url_prefix='/api/network')

_current_network = None


def get_current_network():
    global _current_network
    if _current_network is None:
        _current_network = create_demo_network()
    return _current_network


def set_current_network(network):
    global _current_network
    _current_network = network


@bp.route('', methods=['GET'])
def get_network():
    """Return current network topology as JSON."""
    network = get_current_network()
    return jsonify({
        "nodes": [
            {
                "id": n.id, "type": n.type, "elevation": n.elevation,
                "head": n.head, "demand": n.demand,
                "coordinates": list(n.coordinates)
            }
            for n in network.nodes.values()
        ],
        "pipes": [
            {
                "id": p.id, "start_node": p.start_node, "end_node": p.end_node,
                "length": p.length, "diameter": p.diameter, "roughness": p.roughness
            }
            for p in network.pipes.values()
        ],
        "pumps": [
            {
                "id": pm.id, "pipe_id": pm.pipe_id,
                "speed": pm.speed, "curve": pm.curve
            }
            for pm in network.pumps.values()
        ],
        "prvs": [
            {
                "id": prv.id, "pipe_id": prv.pipe_id,
                "setting": prv.setting, "status": prv.status
            }
            for prv in network.prvs.values()
        ],
        "loops": [
            {"id": l.id, "pipe_ids": l.pipe_ids, "directions": l.directions}
            for l in network.loops
        ]
    })


@bp.route('/demo', methods=['POST'])
def load_demo():
    """Load the built-in demo network."""
    set_current_network(create_demo_network())
    return jsonify({"status": "ok", "message": "Demo network loaded"})


@bp.route('/upload', methods=['POST'])
def upload_network():
    """Upload a JSON network file."""
    if 'file' in request.files:
        import json
        file = request.files['file']
        try:
            data = json.loads(file.read().decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            return jsonify({"error": f"Invalid JSON: {str(e)}"}), 400
    elif request.is_json:
        data = request.get_json()
    else:
        return jsonify({"error": "No JSON file or body provided"}), 400

    errors = validate_network_json(data)
    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    network = load_network_from_json(data)
    set_current_network(network)
    return jsonify({
        "status": "ok",
        "message": f"Network loaded: {len(network.nodes)} nodes, {len(network.pipes)} pipes"
    })
