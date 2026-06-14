"""
Demo water distribution network: 25 nodes, 35 pipes, 3 loops, 1 pump, 1 PRV.
Geographic coordinates centered around a fictional city block.
"""
from solver.network import Node, Pipe, Pump, PRV, Loop, Network


def create_demo_network() -> Network:
    network = Network()

    # Nodes: 1 reservoir, 1 tank, 23 junctions
    nodes_data = [
        ("R1", "reservoir", 100.0, 0.0, (40.7150, -74.0080)),
        ("T1", "tank", 80.0, 0.0, (40.7180, -74.0020)),
        ("J1", "junction", 50.0, 0.005, (40.7145, -74.0070)),
        ("J2", "junction", 48.0, 0.008, (40.7140, -74.0060)),
        ("J3", "junction", 45.0, 0.006, (40.7135, -74.0050)),
        ("J4", "junction", 47.0, 0.010, (40.7130, -74.0040)),
        ("J5", "junction", 44.0, 0.012, (40.7125, -74.0060)),
        ("J6", "junction", 46.0, 0.007, (40.7120, -74.0050)),
        ("J7", "junction", 43.0, 0.009, (40.7115, -74.0040)),
        ("J8", "junction", 42.0, 0.011, (40.7145, -74.0045)),
        ("J9", "junction", 41.0, 0.008, (40.7140, -74.0035)),
        ("J10", "junction", 40.0, 0.006, (40.7135, -74.0025)),
        ("J11", "junction", 44.0, 0.010, (40.7155, -74.0060)),
        ("J12", "junction", 46.0, 0.004, (40.7160, -74.0050)),
        ("J13", "junction", 45.0, 0.007, (40.7165, -74.0040)),
        ("J14", "junction", 43.0, 0.009, (40.7170, -74.0030)),
        ("J15", "junction", 42.0, 0.005, (40.7155, -74.0035)),
        ("J16", "junction", 41.0, 0.008, (40.7160, -74.0025)),
        ("J17", "junction", 40.0, 0.006, (40.7150, -74.0025)),
        ("J18", "junction", 39.0, 0.011, (40.7130, -74.0025)),
        ("J19", "junction", 38.0, 0.007, (40.7125, -74.0035)),
        ("J20", "junction", 44.0, 0.009, (40.7120, -74.0025)),
        ("J21", "junction", 43.0, 0.005, (40.7175, -74.0050)),
        ("J22", "junction", 41.0, 0.008, (40.7170, -74.0060)),
        ("J23", "junction", 42.0, 0.006, (40.7165, -74.0070)),
    ]

    for nid, ntype, elev, demand, coords in nodes_data:
        head = elev
        if ntype == "reservoir":
            head = 100.0
        elif ntype == "tank":
            head = 85.0
        network.add_node(Node(
            id=nid, type=ntype, elevation=elev,
            demand=demand, coordinates=coords, head=head
        ))

    # Pipes: forming 3 loops with cross-connections
    # Roughness varies: 0.00026 (new), 0.0005 (aging), 0.001 (old/corroded), 0.002 (severe)
    pipes_data = [
        # Main trunk from reservoir (newer, large diameter)
        ("P1", "R1", "J1", 200.0, 0.400, 0.00026),
        ("P2", "J1", "J2", 150.0, 0.350, 0.00030),
        ("P3", "J2", "J3", 180.0, 0.300, 0.00040),
        ("P4", "J3", "J4", 160.0, 0.300, 0.00050),
        # Loop 1: J2-J5-J6-J3 (aging zone, moderate condition)
        ("P5", "J2", "J5", 200.0, 0.250, 0.00080),
        ("P6", "J5", "J6", 150.0, 0.250, 0.00100),
        ("P7", "J6", "J7", 180.0, 0.200, 0.00150),
        ("P8", "J3", "J6", 170.0, 0.250, 0.00060),
        # Cross connections (mixed condition)
        ("P9", "J1", "J8", 160.0, 0.300, 0.00035),
        ("P10", "J8", "J9", 140.0, 0.250, 0.00050),
        ("P11", "J9", "J10", 150.0, 0.250, 0.00045),
        ("P12", "J3", "J9", 130.0, 0.200, 0.00070),
        # Loop 2: J1-J11-J12-J8 (newer north branch)
        ("P13", "J1", "J11", 180.0, 0.300, 0.00030),
        ("P14", "J11", "J12", 150.0, 0.250, 0.00035),
        ("P15", "J12", "J13", 160.0, 0.250, 0.00040),
        ("P16", "J13", "J14", 170.0, 0.200, 0.00045),
        ("P17", "J8", "J12", 140.0, 0.200, 0.00050),
        # Loop 3: J12-J15-J16-J13 (moderate)
        ("P18", "J12", "J15", 120.0, 0.200, 0.00055),
        ("P19", "J15", "J16", 130.0, 0.200, 0.00060),
        ("P20", "J16", "J14", 140.0, 0.200, 0.00050),
        ("P21", "J15", "J17", 150.0, 0.150, 0.00065),
        # Connection to tank (newer)
        ("P22", "J14", "T1", 200.0, 0.300, 0.00030),
        # PRV-controlled zone: OLD pipes, high leak susceptibility
        ("P23", "J10", "J18", 160.0, 0.200, 0.00200),
        ("P24", "J18", "J19", 140.0, 0.150, 0.00250),
        ("P25", "J19", "J7", 130.0, 0.150, 0.00200),
        ("P26", "J18", "J20", 120.0, 0.150, 0.00300),
        ("P27", "J4", "J7", 150.0, 0.200, 0.00180),
        # North branch (relatively new)
        ("P28", "J11", "J22", 170.0, 0.200, 0.00035),
        ("P29", "J22", "J23", 140.0, 0.200, 0.00040),
        ("P30", "J23", "J21", 130.0, 0.200, 0.00038),
        ("P31", "J21", "J13", 120.0, 0.200, 0.00042),
        # Additional cross-links (mixed ages)
        ("P32", "J9", "J17", 180.0, 0.150, 0.00070),
        ("P33", "J4", "J19", 160.0, 0.150, 0.00180),
        ("P34", "J6", "J20", 190.0, 0.150, 0.00200),
        ("P35", "J10", "J17", 140.0, 0.150, 0.00060),
    ]

    for pid, sn, en, length, diam, rough in pipes_data:
        network.add_pipe(Pipe(
            id=pid, start_node=sn, end_node=en,
            length=length, diameter=diam, roughness=rough
        ))

    # Pump on reservoir outlet (P1)
    network.add_pump(Pump(
        id="PUMP1",
        pipe_id="P1",
        speed=1.0,
        curve=[(0.0, 50.0), (0.03, 45.0), (0.06, 35.0), (0.10, 20.0)]
    ))

    # PRV before low-elevation zone (on P23: J10->J18)
    # Setting at 65m allows high baseline pressure in degraded zone
    network.add_prv(PRV(
        id="PRV1",
        pipe_id="P23",
        setting=65.0,
        status="active"
    ))

    # PRV2 before aging loop zone (on P5: J2->J5)
    network.add_prv(PRV(
        id="PRV2",
        pipe_id="P5",
        setting=60.0,
        status="active"
    ))

    # Define loops explicitly
    network.add_loop(Loop(
        id="L1",
        pipe_ids=["P3", "P8", "P6", "P5"],
        directions=[1, -1, -1, -1]
    ))
    network.add_loop(Loop(
        id="L2",
        pipe_ids=["P9", "P17", "P14", "P13"],
        directions=[1, 1, -1, -1]
    ))
    network.add_loop(Loop(
        id="L3",
        pipe_ids=["P15", "P20", "P19", "P18"],
        directions=[1, 1, -1, -1]
    ))

    return network


def get_demo_network_json():
    """Return demo network as JSON-serializable dict."""
    network = create_demo_network()
    return {
        "metadata": {
            "name": "Demo District Metered Area",
            "units": "SI",
            "description": "25-node demo network with 3 loops, 1 pump, 1 PRV"
        },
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
            {
                "id": l.id, "pipe_ids": l.pipe_ids, "directions": l.directions
            }
            for l in network.loops
        ]
    }
