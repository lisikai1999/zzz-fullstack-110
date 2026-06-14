"""Validate Darcy-Weisbach headloss: solver vs analytical, deviation < 2%."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import math
from solver.darcy_weisbach import compute_headloss, swamee_jain, analytical_single_pipe
from solver.network import Node, Pipe, Network
from solver.hardy_cross import HardyCrossSolver


def test_swamee_jain_range():
    """Verify Swamee-Jain gives reasonable friction factors."""
    # Turbulent flow in a typical pipe
    f = swamee_jain(0.00026, 0.3, 200000)
    assert 0.01 < f < 0.05, f"Unexpected friction factor: {f}"


def test_single_pipe_analytical():
    """Verify solver headloss matches Darcy-Weisbach analytical within 2%."""
    length = 1000.0
    diameter = 0.3
    roughness = 0.00026
    flow = 0.05

    hf_analytical = analytical_single_pipe(length, diameter, roughness, flow)
    assert hf_analytical > 0, "Analytical headloss should be positive"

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

    deviation_pct = abs(hf_solver - hf_analytical) / hf_analytical * 100
    print(f"Analytical hf: {hf_analytical:.6f} m")
    print(f"Solver hf:     {hf_solver:.6f} m")
    print(f"Deviation:     {deviation_pct:.4f}%")

    assert deviation_pct < 2.0, \
        f"Deviation {deviation_pct:.4f}% exceeds 2% threshold"


def test_series_pipes():
    """Verify series pipes: total headloss = sum of individual headlosses."""
    network = Network()
    network.add_node(Node(id="R1", type="reservoir", elevation=0, head=100.0,
                          coordinates=(0, 0)))
    network.add_node(Node(id="J1", type="junction", elevation=0, demand=0,
                          coordinates=(0, 1)))
    network.add_node(Node(id="J2", type="junction", elevation=0, demand=0.03,
                          coordinates=(0, 2)))
    network.add_pipe(Pipe(id="P1", start_node="R1", end_node="J1",
                          length=500, diameter=0.3, roughness=0.00026))
    network.add_pipe(Pipe(id="P2", start_node="J1", end_node="J2",
                          length=500, diameter=0.3, roughness=0.00026))

    solver = HardyCrossSolver(network, tolerance=1e-6, max_iterations=50)
    result = solver.solve()

    hf_total_solver = 100.0 - result.nodes["J2"]["head"]
    hf_individual = analytical_single_pipe(1000, 0.3, 0.00026, 0.03)

    deviation_pct = abs(hf_total_solver - hf_individual) / hf_individual * 100
    print(f"Series pipes deviation: {deviation_pct:.4f}%")
    assert deviation_pct < 2.0


def test_headloss_sign_convention():
    """Headloss should be positive when flow is positive."""
    hf = compute_headloss(1000, 0.3, 0.00026, 0.05)
    assert hf > 0, "Headloss should be positive for positive flow"

    hf_neg = compute_headloss(1000, 0.3, 0.00026, -0.05)
    assert hf_neg < 0, "Headloss should be negative for negative flow"

    assert abs(abs(hf) - abs(hf_neg)) < 1e-10, "Magnitude should be equal"


def test_zero_flow():
    """Zero flow should give zero headloss."""
    hf = compute_headloss(1000, 0.3, 0.00026, 0.0)
    assert hf == 0.0


if __name__ == "__main__":
    test_swamee_jain_range()
    print("PASS: test_swamee_jain_range")

    test_single_pipe_analytical()
    print("PASS: test_single_pipe_analytical")

    test_series_pipes()
    print("PASS: test_series_pipes")

    test_headloss_sign_convention()
    print("PASS: test_headloss_sign_convention")

    test_zero_flow()
    print("PASS: test_zero_flow")

    print("\nAll Darcy-Weisbach tests passed!")
