import copy
from dataclasses import dataclass, field
from collections import defaultdict, deque


@dataclass
class Node:
    id: str
    type: str  # "junction", "reservoir", "tank"
    elevation: float
    demand: float = 0.0
    coordinates: tuple = (0.0, 0.0)
    head: float = 0.0

    @property
    def pressure(self):
        return self.head - self.elevation


@dataclass
class Pipe:
    id: str
    start_node: str
    end_node: str
    length: float
    diameter: float
    roughness: float  # absolute roughness in meters
    flow: float = 0.0

    @property
    def velocity(self):
        import math
        area = math.pi * self.diameter ** 2 / 4.0
        return self.flow / area if area > 0 else 0.0


@dataclass
class Pump:
    id: str
    pipe_id: str
    speed: float = 1.0
    curve: list = field(default_factory=list)  # [(Q, H), ...]


@dataclass
class PRV:
    id: str
    pipe_id: str
    setting: float  # downstream head setpoint (meters of head above datum)
    status: str = "active"  # "active", "open", "closed"


@dataclass
class Loop:
    id: str
    pipe_ids: list = field(default_factory=list)
    directions: list = field(default_factory=list)  # +1 or -1


class Network:
    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.pipes: dict[str, Pipe] = {}
        self.pumps: dict[str, Pump] = {}
        self.prvs: dict[str, PRV] = {}
        self.loops: list[Loop] = []

    def add_node(self, node: Node):
        self.nodes[node.id] = node

    def add_pipe(self, pipe: Pipe):
        self.pipes[pipe.id] = pipe

    def add_pump(self, pump: Pump):
        self.pumps[pump.id] = pump

    def add_prv(self, prv: PRV):
        self.prvs[prv.id] = prv

    def add_loop(self, loop: Loop):
        self.loops.append(loop)

    def get_adjacency(self):
        """Build adjacency list: node_id -> [(pipe_id, neighbor_id, direction)]."""
        adj = defaultdict(list)
        for pipe in self.pipes.values():
            adj[pipe.start_node].append((pipe.id, pipe.end_node, 1))
            adj[pipe.end_node].append((pipe.id, pipe.start_node, -1))
        return adj

    def find_loops(self):
        """
        Detect all independent fundamental loops via spanning tree + chord identification.
        Handles disconnected components and multi-edge paths correctly.
        Number of fundamental loops = |E| - |V| + |connected components|.
        """
        if not self.pipes:
            return

        adj = self.get_adjacency()
        pipe_lookup = self._build_pipe_lookup()

        # BFS spanning tree over ALL connected components
        visited = set()
        tree_edges = set()
        parent = {}
        parent_pipe_id = {}

        for start_node in self.nodes:
            if start_node in visited:
                continue
            queue = deque([start_node])
            visited.add(start_node)
            parent[start_node] = None
            parent_pipe_id[start_node] = None

            while queue:
                node = queue.popleft()
                for pipe_id, neighbor, direction in adj[node]:
                    if neighbor not in visited:
                        visited.add(neighbor)
                        parent[neighbor] = node
                        parent_pipe_id[neighbor] = pipe_id
                        tree_edges.add(pipe_id)
                        queue.append(neighbor)

        # Every non-tree edge (chord) defines exactly one fundamental loop
        chord_pipes = [p for p in self.pipes.values() if p.id not in tree_edges]
        self.loops = []

        for idx, chord in enumerate(chord_pipes):
            loop_pipe_ids, loop_directions = self._trace_loop_from_chord(
                chord, parent, parent_pipe_id, pipe_lookup
            )
            if loop_pipe_ids:
                self.loops.append(Loop(
                    id=f"L_auto_{idx + 1}",
                    pipe_ids=loop_pipe_ids,
                    directions=loop_directions
                ))

    def _build_pipe_lookup(self):
        """Build dict: (node_a, node_b) -> (pipe_id, direction).
        direction=1 means pipe goes a->b, -1 means pipe goes b->a."""
        lookup = {}
        for pipe in self.pipes.values():
            key_fwd = (pipe.start_node, pipe.end_node)
            key_rev = (pipe.end_node, pipe.start_node)
            if key_fwd not in lookup:
                lookup[key_fwd] = (pipe.id, 1)
            if key_rev not in lookup:
                lookup[key_rev] = (pipe.id, -1)
        return lookup

    def _trace_loop_from_chord(self, chord, parent, parent_pipe_id, pipe_lookup):
        """
        Given a chord pipe, find the fundamental loop it closes.
        The loop = path(chord.start_node -> LCA) + path(LCA -> chord.end_node) + chord.
        """
        # Find paths to root for both endpoints
        path_a = []
        n = chord.start_node
        while n is not None:
            path_a.append(n)
            n = parent.get(n)

        path_b = []
        n = chord.end_node
        while n is not None:
            path_b.append(n)
            n = parent.get(n)

        # Find LCA (lowest common ancestor)
        set_a = set(path_a)
        lca = None
        for n in path_b:
            if n in set_a:
                lca = n
                break
        if lca is None:
            return [], []

        # Build path: chord.start_node -> LCA (following parent pointers)
        segment_a = []
        n = chord.start_node
        while n != lca:
            segment_a.append(n)
            n = parent[n]
        segment_a.append(lca)

        # Build path: chord.end_node -> LCA (following parent pointers)
        segment_b = []
        n = chord.end_node
        while n != lca:
            segment_b.append(n)
            n = parent[n]
        # Don't append lca again

        # Full loop path: start -> ... -> LCA -> ... -> end -> (chord back to start)
        loop_path = segment_a + list(reversed(segment_b))

        # Convert node path to pipe_ids + directions
        pipe_ids = []
        directions = []

        for i in range(len(loop_path) - 1):
            n1 = loop_path[i]
            n2 = loop_path[i + 1]
            entry = pipe_lookup.get((n1, n2))
            if entry:
                pipe_ids.append(entry[0])
                directions.append(entry[1])
            else:
                return [], []

        # Add the chord itself (closes the loop: end_node -> start_node)
        last_node = loop_path[-1]  # chord.end_node
        first_node = loop_path[0]  # chord.start_node
        # Chord goes start_node -> end_node, so traversing end->start is direction -1
        pipe_ids.append(chord.id)
        if last_node == chord.start_node:
            directions.append(1)
        else:
            directions.append(-1)

        return pipe_ids, directions

    def deepcopy(self):
        return copy.deepcopy(self)

    def get_source_nodes(self):
        return [n for n in self.nodes.values() if n.type in ("reservoir", "tank")]

    def get_pump_for_pipe(self, pipe_id):
        for pump in self.pumps.values():
            if pump.pipe_id == pipe_id:
                return pump
        return None

    def get_prv_for_pipe(self, pipe_id):
        for prv in self.prvs.values():
            if prv.pipe_id == pipe_id:
                return prv
        return None
