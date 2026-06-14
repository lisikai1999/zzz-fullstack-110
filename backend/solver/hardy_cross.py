import math
from collections import deque
from dataclasses import dataclass

from .network import Network
from .darcy_weisbach import compute_headloss
from .components import evaluate_pump_head, evaluate_pump_derivative, evaluate_prv_status


@dataclass
class SolverResult:
    nodes: dict  # {node_id: {head, pressure, elevation, demand}}
    pipes: dict  # {pipe_id: {flow, velocity, headloss}}
    iterations: int
    converged: bool
    max_residual: float


class HardyCrossSolver:
    def __init__(self, network: Network, tolerance=1e-4, max_iterations=100):
        self.network = network
        self.tolerance = tolerance
        self.max_iterations = max_iterations

    def solve(self) -> SolverResult:
        if not self.network.loops:
            self.network.find_loops()

        self._set_source_heads()
        self._initialize_flows()
        self._compute_nodal_heads()

        converged = False
        max_residual = float('inf')
        iteration = 0

        for iteration in range(1, self.max_iterations + 1):
            self._update_prv_status()
            max_correction = 0.0

            for loop in self.network.loops:
                delta_q = self._compute_loop_correction(loop)
                if abs(delta_q) > max_correction:
                    max_correction = abs(delta_q)
                self._apply_correction(loop, delta_q)

            max_residual = max_correction
            if max_correction < self.tolerance:
                converged = True
                break

            self._compute_nodal_heads()

        self._compute_nodal_heads()

        return SolverResult(
            nodes=self._build_node_results(),
            pipes=self._build_pipe_results(),
            iterations=iteration,
            converged=converged,
            max_residual=max_residual
        )

    def _set_source_heads(self):
        for node in self.network.nodes.values():
            if node.type == "reservoir":
                node.head = node.head if node.head > 0 else node.elevation
            elif node.type == "tank":
                node.head = node.head if node.head > 0 else node.elevation

    def _initialize_flows(self):
        """Initialize flows satisfying continuity via spanning tree downstream demand."""
        adj = self.network.get_adjacency()
        sources = self.network.get_source_nodes()
        if not sources:
            return

        for pipe in self.network.pipes.values():
            pipe.flow = 0.0

        # Build spanning tree via BFS from sources
        parent = {}
        parent_pipe = {}
        parent_dir = {}
        visited = set()
        queue = deque()

        for src in sources:
            queue.append(src.id)
            visited.add(src.id)
            parent[src.id] = None

        while queue:
            node_id = queue.popleft()
            for pipe_id, neighbor, direction in adj[node_id]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    parent[neighbor] = node_id
                    parent_pipe[neighbor] = pipe_id
                    parent_dir[neighbor] = direction
                    queue.append(neighbor)

        # Compute downstream demand for each node (sum of subtree demands)
        downstream_demand = {}
        for node in self.network.nodes.values():
            downstream_demand[node.id] = node.demand

        # Process in reverse BFS order (leaves first)
        topo_order = list(parent.keys())
        for node_id in reversed(topo_order):
            if parent[node_id] is not None:
                downstream_demand[parent[node_id]] += downstream_demand[node_id]

        # Assign flows on tree edges: flow = downstream demand of child subtree
        for node_id in topo_order:
            if parent[node_id] is None:
                continue
            pipe_id = parent_pipe[node_id]
            direction = parent_dir[node_id]
            self.network.pipes[pipe_id].flow = downstream_demand[node_id] * direction

    def _update_prv_status(self):
        for prv in self.network.prvs.values():
            pipe = self.network.pipes[prv.pipe_id]
            up_node = self.network.nodes[pipe.start_node]
            down_node = self.network.nodes[pipe.end_node]
            prv.status = evaluate_prv_status(
                prv, up_node.head, down_node.head, pipe.flow
            )

    def _compute_loop_correction(self, loop) -> float:
        numerator = 0.0
        denominator = 0.0

        for pipe_id, direction in zip(loop.pipe_ids, loop.directions):
            pipe = self.network.pipes[pipe_id]

            prv = self.network.get_prv_for_pipe(pipe_id)
            if prv and prv.status == "active":
                continue

            q = pipe.flow
            hf = compute_headloss(pipe.length, pipe.diameter, pipe.roughness, q)

            pump = self.network.get_pump_for_pipe(pipe_id)
            if pump:
                h_pump = evaluate_pump_head(pump, q)
                hf -= h_pump * (1 if q >= 0 else -1)

            numerator += direction * hf

            if abs(q) > 1e-10:
                denominator += 2.0 * abs(hf) / abs(q)
                if pump:
                    denominator += abs(evaluate_pump_derivative(pump, q))

        if abs(denominator) < 1e-12:
            return 0.0

        return -numerator / denominator

    def _apply_correction(self, loop, delta_q):
        for pipe_id, direction in zip(loop.pipe_ids, loop.directions):
            prv = self.network.get_prv_for_pipe(pipe_id)
            if prv and prv.status == "active":
                continue
            self.network.pipes[pipe_id].flow += direction * delta_q

    def _compute_nodal_heads(self):
        """BFS from source nodes computing heads via headloss along pipes."""
        sources = self.network.get_source_nodes()
        if not sources:
            return

        adj = self.network.get_adjacency()
        visited = set()
        queue = deque()

        for src in sources:
            visited.add(src.id)
            queue.append(src.id)

        while queue:
            node_id = queue.popleft()
            node = self.network.nodes[node_id]

            for pipe_id, neighbor, direction in adj[node_id]:
                if neighbor in visited:
                    continue

                pipe = self.network.pipes[pipe_id]

                prv = self.network.get_prv_for_pipe(pipe_id)
                if prv and prv.status == "active":
                    # PRV controls downstream node: set head = setting + elevation
                    neighbor_node = self.network.nodes[neighbor]
                    # Determine if neighbor is downstream of PRV
                    # PRV is on this pipe; downstream = end_node of pipe
                    if neighbor == pipe.end_node:
                        neighbor_node.head = prv.setting + neighbor_node.elevation
                    else:
                        # Traversing backwards through PRV — use normal headloss
                        hf = compute_headloss(pipe.length, pipe.diameter, pipe.roughness, pipe.flow)
                        neighbor_node.head = node.head + hf
                else:
                    hf = compute_headloss(pipe.length, pipe.diameter, pipe.roughness, pipe.flow)

                    pump = self.network.get_pump_for_pipe(pipe_id)
                    pump_head = 0.0
                    if pump:
                        pump_head = evaluate_pump_head(pump, pipe.flow)

                    if direction == 1:
                        # Traversing start->end: head drops by headloss, gains from pump
                        self.network.nodes[neighbor].head = node.head - hf + pump_head
                    else:
                        # Traversing end->start: head increases by headloss
                        self.network.nodes[neighbor].head = node.head + hf - pump_head

                visited.add(neighbor)
                queue.append(neighbor)

    def _build_node_results(self):
        results = {}
        for node in self.network.nodes.values():
            results[node.id] = {
                "id": node.id,
                "type": node.type,
                "elevation": node.elevation,
                "head": round(node.head, 4),
                "pressure": round(node.pressure, 4),
                "demand": node.demand,
                "coordinates": list(node.coordinates)
            }
        return results

    def _build_pipe_results(self):
        results = {}
        for pipe in self.network.pipes.values():
            hf = compute_headloss(pipe.length, pipe.diameter, pipe.roughness, pipe.flow)
            results[pipe.id] = {
                "id": pipe.id,
                "start_node": pipe.start_node,
                "end_node": pipe.end_node,
                "flow": round(pipe.flow, 6),
                "velocity": round(pipe.velocity, 4),
                "headloss": round(hf, 4)
            }
        return results
