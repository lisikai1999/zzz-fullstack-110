<template>
  <div class="pressure-mgmt">
    <div class="content-grid">
      <div class="left-panel">
        <ScenarioPanel @compare="handleCompare" @clear="handleClear" />

        <!-- Comparison Summary Table -->
        <div class="summary" v-if="simulationStore.scenarioResults.length">
          <h4>方案对比摘要</h4>
          <table>
            <thead>
              <tr>
                <th>方案</th>
                <th>平均压力(m)</th>
                <th>漏损量(m³/h)</th>
                <th>漏损率(%)</th>
                <th>减漏(%)</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="simulationStore.baselineResult" class="baseline-row">
                <td><b>基线</b></td>
                <td>{{ simulationStore.baselineResult.avg_pressure?.toFixed(2) }}</td>
                <td>{{ simulationStore.baselineResult.leakage_volume_m3h?.toFixed(1) }}</td>
                <td class="rate-cell danger">
                  {{ simulationStore.baselineResult.leakage_rate_pct?.toFixed(1) }}%
                </td>
                <td>-</td>
              </tr>
              <tr v-for="(s, i) in simulationStore.scenarioResults" :key="i">
                <td>方案{{ i + 1 }}</td>
                <td>{{ s.avg_pressure?.toFixed(2) }}</td>
                <td>{{ s.leakage_volume_m3h?.toFixed(1) }}</td>
                <td :class="rateClass(s.leakage_rate_pct)">
                  {{ s.leakage_rate_pct?.toFixed(1) }}%
                </td>
                <td :class="{ positive: s.leakage_reduction_pct > 0 }">
                  {{ s.leakage_reduction_pct > 0 ? '↓' : '' }}{{ s.leakage_reduction_pct?.toFixed(1) }}%
                </td>
              </tr>
            </tbody>
          </table>

          <!-- Absolute savings highlight -->
          <div v-if="bestScenario" class="savings-highlight">
            <span class="savings-icon">💧</span>
            最优方案可减少漏损
            <b>{{ savedVolume.toFixed(1) }} m³/h</b>
            (约 <b>{{ (savedVolume * 24).toFixed(0) }} m³/天</b>)
          </div>
        </div>
      </div>
      <div class="right-panel">
        <PressureChart
          :baseline="simulationStore.baselineResult"
          :scenarios="simulationStore.scenarioResults"
          title="各节点压力分布对比"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import ScenarioPanel from '../components/ScenarioPanel.vue'
import PressureChart from '../components/PressureChart.vue'
import { useSimulationStore } from '../stores/simulation'

const simulationStore = useSimulationStore()

const bestScenario = computed(() => {
  if (!simulationStore.scenarioResults.length) return null
  return simulationStore.scenarioResults.reduce((best, s) =>
    s.leakage_reduction_pct > (best?.leakage_reduction_pct || 0) ? s : best
  , null)
})

const savedVolume = computed(() => {
  if (!bestScenario.value || !simulationStore.baselineResult) return 0
  return simulationStore.baselineResult.leakage_volume_m3h - bestScenario.value.leakage_volume_m3h
})

function rateClass(rate) {
  if (rate > 25) return 'rate-cell danger'
  if (rate > 15) return 'rate-cell warning'
  return 'rate-cell good'
}

async function handleCompare(scenarios) {
  await simulationStore.compareScenarios(scenarios)
}

function handleClear() {
  simulationStore.clearScenarios()
}
</script>

<style scoped>
.pressure-mgmt { height: calc(100vh - 88px); }
.content-grid { height: 100%; display: grid; grid-template-columns: 420px 1fr; gap: 12px; }

.left-panel { display: flex; flex-direction: column; gap: 12px; overflow-y: auto; }
.right-panel {
  background: white; border-radius: 8px; padding: 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}

.summary {
  background: white; border-radius: 8px; padding: 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}
.summary h4 { font-size: 13px; margin-bottom: 10px; color: #333; }
.summary table { width: 100%; font-size: 12px; border-collapse: collapse; }
.summary th, .summary td { padding: 8px 6px; text-align: center; border-bottom: 1px solid #f0f0f0; }
.summary th { color: #666; font-weight: 500; background: #f8f9fa; }
.baseline-row { background: #f8f9fa; }

.rate-cell { font-weight: 600; }
.rate-cell.danger { color: #e63946; }
.rate-cell.warning { color: #f4a261; }
.rate-cell.good { color: #06d6a0; }
.positive { color: #06d6a0; font-weight: 600; }

.savings-highlight {
  margin-top: 12px;
  padding: 10px 14px;
  background: linear-gradient(135deg, #e0fff5, #d0f0ff);
  border-radius: 8px;
  font-size: 13px;
  color: #333;
  border-left: 4px solid #06d6a0;
}
.savings-icon { font-size: 16px; margin-right: 4px; }
</style>
