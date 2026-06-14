"""Pressure management scenarios: adjust valves/pumps, evaluate leakage reduction."""
import math
import numpy as np
from solver.network import Network
from solver.hardy_cross import HardyCrossSolver


def compute_pipe_leak_parameters(network: Network):
    """
    Compute per-pipe leak susceptibility (C_i) and pressure exponent (alpha_i).

    Factors influencing C_i:
    - Pipe length: longer pipes have more potential leak points
    - Pipe diameter: smaller pipes (older distribution mains) leak more per unit
    - Roughness: higher roughness implies older/corroded pipe = more leaks
    - A reference coefficient scaled so total network leakage ~ 20-25%

    Factor influencing alpha_i:
    - Pipe condition (roughness proxy): deteriorated pipes have alpha closer to 1.5
      (background leakage from many small cracks), good pipes closer to 0.5
      (burst-dominated, less pressure-sensitive)
    """
    pipe_params = {}

    # Reference: a "standard" pipe (L=150m, D=0.25m, roughness=0.00026)
    # should contribute ~0.0008 m³/s leakage at 50m pressure with alpha=1.0
    BASE_C = 4.0e-7  # base coefficient per meter of pipe

    for pipe in network.pipes.values():
        # Length factor: proportional to pipe length
        length_factor = pipe.length / 150.0

        # Diameter factor: smaller pipes leak more per length (more joints, thinner walls)
        # Normalized so D=0.25 gives factor=1.0
        diameter_factor = (0.25 / max(pipe.diameter, 0.05)) ** 0.8

        # Condition factor from roughness: higher roughness = worse condition
        # roughness 0.00026 = new, 0.001+ = severely corroded
        # Exponential response: corroded pipes are MUCH more leak-prone
        rel_roughness = (pipe.roughness - 0.00026) / 0.00026
        condition_factor = 1.0 + 8.0 * (rel_roughness ** 0.7)
        condition_factor = max(0.5, min(condition_factor, 12.0))

        # Combined susceptibility
        c_i = BASE_C * length_factor * diameter_factor * condition_factor

        # Alpha per pipe: corroded pipes are more pressure-sensitive
        # Good condition: alpha ~ 0.5 (burst-type), poor condition: alpha ~ 1.5
        alpha_i = 0.5 + min(condition_factor, 4.0) * 0.25
        alpha_i = max(0.5, min(alpha_i, 1.5))

        pipe_params[pipe.id] = {
            'C': c_i,
            'alpha': alpha_i,
            'length_factor': length_factor,
            'diameter_factor': diameter_factor,
            'condition_factor': condition_factor
        }

    return pipe_params


def compute_node_leak_params(network: Network, pipe_params: dict):
    """
    Aggregate pipe-level leak parameters to nodes.
    Each node's leakage is the sum of half-pipe contributions from connected pipes.
    Returns: {node_id: {'C': total_C, 'alpha': weighted_avg_alpha}}
    """
    node_params = {nid: {'C': 0.0, 'alpha_sum': 0.0, 'weight': 0.0}
                   for nid in network.nodes if network.nodes[nid].type == 'junction'}

    for pipe in network.pipes.values():
        params = pipe_params[pipe.id]
        half_c = params['C'] / 2.0

        for nid in [pipe.start_node, pipe.end_node]:
            if nid in node_params:
                node_params[nid]['C'] += half_c
                node_params[nid]['alpha_sum'] += params['alpha'] * half_c
                node_params[nid]['weight'] += half_c

    result = {}
    for nid, p in node_params.items():
        if p['weight'] > 0:
            result[nid] = {
                'C': p['C'],
                'alpha': p['alpha_sum'] / p['weight']
            }
        else:
            result[nid] = {'C': 0.0, 'alpha': 1.0}

    return result


def compute_leakage_metrics(pressures: dict, network: Network, alpha_override: float = None):
    """
    Compute leakage using per-node differentiated model.
    Q_leak_i = C_i * P_i^(alpha_i)

    alpha_override: if set, overrides per-pipe alpha (for backward compatibility)
    Returns: (leakage_m3h, leakage_rate_pct, total_supply_m3h, per_node_leak)
    """
    pipe_params = compute_pipe_leak_parameters(network)
    node_params = compute_node_leak_params(network, pipe_params)

    total_leak_m3s = 0.0
    total_demand_m3s = 0.0
    per_node_leak = {}

    for node in network.nodes.values():
        if node.type != 'junction':
            continue
        total_demand_m3s += node.demand

        p = max(pressures.get(node.id, 0), 0)
        params = node_params.get(node.id, {'C': 0, 'alpha': 1.0})

        alpha_i = alpha_override if alpha_override is not None else params['alpha']
        leak_i = params['C'] * (p ** alpha_i)

        total_leak_m3s += leak_i
        per_node_leak[node.id] = leak_i * 3600  # m³/h

    total_supply_m3s = total_demand_m3s + total_leak_m3s
    leakage_rate_pct = (total_leak_m3s / total_supply_m3s * 100) if total_supply_m3s > 0 else 0

    return (
        total_leak_m3s * 3600,
        leakage_rate_pct,
        total_supply_m3s * 3600,
        per_node_leak
    )


class ScenarioResult:
    def __init__(self, pressures, flows, avg_pressure, leakage_reduction_pct,
                 leakage_volume_m3h, leakage_rate_pct, per_node_leak, config):
        self.pressures = pressures
        self.flows = flows
        self.avg_pressure = avg_pressure
        self.leakage_reduction_pct = leakage_reduction_pct
        self.leakage_volume_m3h = leakage_volume_m3h
        self.leakage_rate_pct = leakage_rate_pct
        self.per_node_leak = per_node_leak
        self.config = config

    def to_dict(self):
        return {
            "pressures": self.pressures,
            "flows": self.flows,
            "avg_pressure": round(self.avg_pressure, 4),
            "leakage_reduction_pct": round(self.leakage_reduction_pct, 2),
            "leakage_volume_m3h": round(self.leakage_volume_m3h, 3),
            "leakage_rate_pct": round(self.leakage_rate_pct, 2),
            "per_node_leak_m3h": {k: round(v, 4) for k, v in self.per_node_leak.items()},
            "config": self.config
        }


class ScenarioRunner:
    def __init__(self, network: Network, tolerance=1e-4, max_iterations=100):
        self.network = network
        self.tolerance = tolerance
        self.max_iterations = max_iterations
        self._base_result = None
        self._base_leakage = None

    def get_base_result(self):
        """Solve with original settings to get baseline."""
        if self._base_result is None:
            base_net = self.network.deepcopy()
            solver = HardyCrossSolver(base_net, self.tolerance, self.max_iterations)
            self._base_result = solver.solve()
        return self._base_result

    def get_base_leakage(self):
        """Get baseline leakage metrics."""
        if self._base_leakage is None:
            base_result = self.get_base_result()
            base_pressures = {
                nid: data["pressure"] for nid, data in base_result.nodes.items()
                if data["type"] == "junction"
            }
            self._base_leakage = compute_leakage_metrics(base_pressures, self.network)
        return self._base_leakage

    def run_scenario(self, valve_settings: dict = None, pump_speeds: dict = None,
                     alpha: float = None) -> ScenarioResult:
        """
        Run a pressure management scenario.
        alpha: if provided, overrides per-pipe alpha values globally
        """
        scenario_net = self.network.deepcopy()

        if valve_settings:
            for prv_id, setting in valve_settings.items():
                if prv_id in scenario_net.prvs:
                    scenario_net.prvs[prv_id].setting = float(setting)

        if pump_speeds:
            for pump_id, speed in pump_speeds.items():
                if pump_id in scenario_net.pumps:
                    scenario_net.pumps[pump_id].speed = float(speed)

        solver = HardyCrossSolver(scenario_net, self.tolerance, self.max_iterations)
        result = solver.solve()

        junction_pressures_scenario = {
            nid: data["pressure"] for nid, data in result.nodes.items()
            if data["type"] == "junction"
        }

        # Compute leakage with differentiated model
        leak_vol, leak_rate, _, per_node_leak = compute_leakage_metrics(
            junction_pressures_scenario, self.network, alpha
        )

        # Compute reduction vs baseline
        base_leak_vol, _, _, _ = self.get_base_leakage()
        if base_leak_vol > 0:
            leakage_reduction = (1.0 - leak_vol / base_leak_vol) * 100.0
        else:
            leakage_reduction = 0.0

        avg_pressure = np.mean(list(junction_pressures_scenario.values()))

        config = {
            "valve_settings": valve_settings or {},
            "pump_speeds": pump_speeds or {},
            "alpha": alpha
        }

        return ScenarioResult(
            pressures=junction_pressures_scenario,
            flows={pid: data["flow"] for pid, data in result.pipes.items()},
            avg_pressure=avg_pressure,
            leakage_reduction_pct=leakage_reduction,
            leakage_volume_m3h=leak_vol,
            leakage_rate_pct=leak_rate,
            per_node_leak=per_node_leak,
            config=config
        )

    def compare_scenarios(self, scenarios: list[dict]) -> list[dict]:
        """Run multiple scenarios and return comparison results."""
        results = []
        for scenario_config in scenarios:
            result = self.run_scenario(
                valve_settings=scenario_config.get("valve_settings"),
                pump_speeds=scenario_config.get("pump_speeds"),
                alpha=scenario_config.get("alpha")
            )
            results.append(result.to_dict())
        return results
