"""Leak localization via sensitivity matrix inversion."""
import numpy as np
from scipy.optimize import nnls


class LeakLocalizer:
    def __init__(self, sensitivity_matrix: np.ndarray,
                 measurement_nodes: list[str],
                 candidate_nodes: list[str]):
        self.S = sensitivity_matrix
        self.measurement_nodes = measurement_nodes
        self.candidate_nodes = candidate_nodes

    def localize(self, measured_pressures: dict, modeled_pressures: dict) -> dict:
        """
        Compute leak probability at each candidate node.
        measured_pressures: {node_id: pressure} (from field measurements or simulated leak)
        modeled_pressures: {node_id: pressure} (from no-leak model)
        Returns: {node_id: probability}
        """
        residual = np.array([
            measured_pressures.get(m, 0) - modeled_pressures.get(m, 0)
            for m in self.measurement_nodes
        ])

        # Non-negative least squares (leaks are positive outflows -> negative pressure change)
        # residual is typically negative (leaks reduce pressure), so negate for NNLS
        neg_residual = -residual
        neg_residual = np.maximum(neg_residual, 0)

        neg_S = -self.S
        try:
            q_leak, _ = nnls(neg_S, neg_residual)
        except Exception:
            q_leak = np.zeros(len(self.candidate_nodes))

        total = np.sum(q_leak)
        if total > 1e-12:
            probabilities = q_leak / total
        else:
            probabilities = np.zeros(len(self.candidate_nodes))

        return {
            node_id: float(prob)
            for node_id, prob in zip(self.candidate_nodes, probabilities)
        }

    def get_top_leaks(self, probabilities: dict, n=5) -> list:
        """Return top-N most likely leak locations."""
        sorted_leaks = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)
        return sorted_leaks[:n]
