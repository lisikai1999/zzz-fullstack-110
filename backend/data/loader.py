"""JSON file loader for user-uploaded network data."""
from solver.network import Node, Pipe, Pump, PRV, Loop, Network


def load_network_from_json(data: dict) -> Network:
    """Parse JSON dict into Network object. Validates required fields."""
    network = Network()

    for node_data in data.get("nodes", []):
        network.add_node(Node(
            id=node_data["id"],
            type=node_data.get("type", "junction"),
            elevation=float(node_data.get("elevation", 0)),
            demand=float(node_data.get("demand", 0)),
            coordinates=tuple(node_data.get("coordinates", [0, 0])),
            head=float(node_data.get("head", node_data.get("elevation", 0)))
        ))

    for pipe_data in data.get("pipes", []):
        network.add_pipe(Pipe(
            id=pipe_data["id"],
            start_node=pipe_data["start_node"],
            end_node=pipe_data["end_node"],
            length=float(pipe_data["length"]),
            diameter=float(pipe_data["diameter"]),
            roughness=float(pipe_data.get("roughness", 0.00026))
        ))

    for pump_data in data.get("pumps", []):
        network.add_pump(Pump(
            id=pump_data["id"],
            pipe_id=pump_data["pipe_id"],
            speed=float(pump_data.get("speed", 1.0)),
            curve=pump_data.get("curve", [])
        ))

    for prv_data in data.get("prvs", []):
        network.add_prv(PRV(
            id=prv_data["id"],
            pipe_id=prv_data["pipe_id"],
            setting=float(prv_data["setting"]),
            status=prv_data.get("status", "active")
        ))

    for loop_data in data.get("loops", []):
        network.add_loop(Loop(
            id=loop_data["id"],
            pipe_ids=loop_data["pipe_ids"],
            directions=loop_data["directions"]
        ))

    if not network.loops:
        network.find_loops()

    return network


def validate_network_json(data: dict) -> list[str]:
    """Return list of validation errors (empty = valid)."""
    errors = []

    if "nodes" not in data or not data["nodes"]:
        errors.append("Network must have at least one node")
        return errors

    if "pipes" not in data or not data["pipes"]:
        errors.append("Network must have at least one pipe")
        return errors

    node_ids = {n["id"] for n in data["nodes"]}
    has_source = any(n.get("type") in ("reservoir", "tank") for n in data["nodes"])
    if not has_source:
        errors.append("Network must have at least one reservoir or tank")

    for pipe in data["pipes"]:
        if pipe.get("start_node") not in node_ids:
            errors.append(f"Pipe {pipe['id']}: start_node '{pipe.get('start_node')}' not found")
        if pipe.get("end_node") not in node_ids:
            errors.append(f"Pipe {pipe['id']}: end_node '{pipe.get('end_node')}' not found")
        if float(pipe.get("diameter", 0)) <= 0:
            errors.append(f"Pipe {pipe['id']}: diameter must be positive")
        if float(pipe.get("length", 0)) <= 0:
            errors.append(f"Pipe {pipe['id']}: length must be positive")

    pipe_ids = {p["id"] for p in data["pipes"]}
    for pump in data.get("pumps", []):
        if pump.get("pipe_id") not in pipe_ids:
            errors.append(f"Pump {pump['id']}: pipe_id '{pump.get('pipe_id')}' not found")

    for prv in data.get("prvs", []):
        if prv.get("pipe_id") not in pipe_ids:
            errors.append(f"PRV {prv['id']}: pipe_id '{prv.get('pipe_id')}' not found")

    return errors
