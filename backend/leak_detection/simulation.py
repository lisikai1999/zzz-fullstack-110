"""Simulate measured pressures by injecting leaks + noise."""
import numpy as np
from solver.network import Network
from solver.hardy_cross import HardyCrossSolver


def simulate_leak(network: Network, leak_node: str, leak_flow: float,
                  tolerance=1e-4, max_iterations=100) -> dict:
    """
    Inject a leak at the given node and solve the network.
    Returns pressures at all junction nodes.
    """
    leaked_network = network.deepcopy()
    leaked_network.nodes[leak_node].demand += leak_flow

    solver = HardyCrossSolver(leaked_network, tolerance, max_iterations)
    result = solver.solve()

    return {
        node_id: data["pressure"]
        for node_id, data in result.nodes.items()
        if data["type"] == "junction"
    }


def simulate_measured_pressures(network: Network, leak_node: str,
                                 leak_flow: float, noise_stddev=0.1,
                                 tolerance=1e-4, max_iterations=100) -> dict:
    """
    Simulate field measurements: inject leak + add Gaussian noise.
    """
    pressures = simulate_leak(network, leak_node, leak_flow, tolerance, max_iterations)

    noisy = {}
    for node_id, pressure in pressures.items():
        noisy[node_id] = pressure + np.random.normal(0, noise_stddev)

    return noisy


def get_baseline_pressures(network: Network, tolerance=1e-4, max_iterations=100) -> dict:
    """Solve network without leaks to get baseline pressures."""
    clean_network = network.deepcopy()
    solver = HardyCrossSolver(clean_network, tolerance, max_iterations)
    result = solver.solve()

    return {
        node_id: data["pressure"]
        for node_id, data in result.nodes.items()
        if data["type"] == "junction"
    }
