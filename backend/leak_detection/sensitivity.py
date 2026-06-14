"""Build sensitivity matrix: ∂P/∂Q_leak at each node."""
import numpy as np
from solver.network import Network
from solver.hardy_cross import HardyCrossSolver


class SensitivityMatrixBuilder:
    def __init__(self, network: Network, measurement_nodes: list[str] = None,
                 candidate_nodes: list[str] = None, tolerance=1e-4, max_iterations=100):
        self.network = network
        self.tolerance = tolerance
        self.max_iterations = max_iterations

        junction_ids = [n.id for n in network.nodes.values() if n.type == "junction"]
        self.measurement_nodes = measurement_nodes or junction_ids
        self.candidate_nodes = candidate_nodes or junction_ids

    def build(self, perturbation_flow=0.001) -> np.ndarray:
        """
        Build sensitivity matrix S[i,j] = ΔP_i / ΔQ_j
        where i = measurement node index, j = candidate leak node index.
        """
        base_network = self.network.deepcopy()
        base_solver = HardyCrossSolver(base_network, self.tolerance, self.max_iterations)
        base_result = base_solver.solve()

        base_pressures = np.array([
            base_result.nodes[m]["pressure"] for m in self.measurement_nodes
        ])

        n_meas = len(self.measurement_nodes)
        n_cand = len(self.candidate_nodes)
        S = np.zeros((n_meas, n_cand))

        for j, candidate in enumerate(self.candidate_nodes):
            perturbed_network = self.network.deepcopy()
            perturbed_network.nodes[candidate].demand += perturbation_flow

            perturbed_solver = HardyCrossSolver(
                perturbed_network, self.tolerance, self.max_iterations
            )
            perturbed_result = perturbed_solver.solve()

            perturbed_pressures = np.array([
                perturbed_result.nodes[m]["pressure"] for m in self.measurement_nodes
            ])

            S[:, j] = (perturbed_pressures - base_pressures) / perturbation_flow

        return S

    def get_measurement_nodes(self):
        return self.measurement_nodes

    def get_candidate_nodes(self):
        return self.candidate_nodes
