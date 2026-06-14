<template>
  <div class="leak-detection">
    <div class="controls">
      <h3>漏损检测分析</h3>
      <div class="control-row">
        <label>模拟漏损节点:</label>
        <select v-model="leakNode">
          <option v-for="node in junctionNodes" :key="node.id" :value="node.id">
            {{ node.id }}
          </option>
        </select>
      </div>
      <div class="control-row">
        <label>漏损流量 (L/s):</label>
        <input type="number" v-model.number="leakFlowLps" step="1" min="1" max="50" />
      </div>
      <div class="control-row">
        <label>测量噪声 σ (m):</label>
        <input type="number" v-model.number="noiseStddev" step="0.05" min="0" max="1" />
      </div>
      <button @click="runDetection" :disabled="loading" class="btn btn-primary">
        {{ loading ? '计算中...' : '运行漏损检测' }}
      </button>
    </div>

    <div class="content-grid">
      <div class="map-panel">
        <LeakHeatmap
          :nodes="networkStore.nodes"
          :pipes="networkStore.pipes"
          :probabilities="probabilities"
        />
      </div>
      <div class="results-panel">
        <div v-if="simulationStore.leakResult">
          <h4>检测结果</h4>
          <p v-if="simulationStore.leakResult.injected_leak" class="injected">
            注入漏损: 节点 {{ simulationStore.leakResult.injected_leak.node }},
            流量 {{ (simulationStore.leakResult.injected_leak.flow * 1000).toFixed(1) }} L/s
          </p>
          <h4>最可能漏损位置:</h4>
          <div class="leak-table">
            <div v-for="leak in simulationStore.leakResult.top_leaks" :key="leak.node"
                 class="leak-row" :class="{ highlight: leak.node === leakNode }">
              <span class="node-id">{{ leak.node }}</span>
              <div class="prob-bar-container">
                <div class="prob-bar" :style="{ width: (leak.probability * 100) + '%' }"></div>
              </div>
              <span class="prob-value">{{ (leak.probability * 100).toFixed(1) }}%</span>
            </div>
          </div>

          <h4>压力残差 (实测-模拟):</h4>
          <div class="residual-table">
            <div v-for="(val, id) in topResiduals" :key="id" class="residual-row">
              <span>{{ id }}</span>
              <span :class="{ negative: val < 0 }">{{ val.toFixed(3) }} m</span>
            </div>
          </div>
        </div>
        <p v-else class="hint">配置参数后点击"运行漏损检测"</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import LeakHeatmap from '../components/LeakHeatmap.vue'
import { useNetworkStore } from '../stores/network'
import { useSimulationStore } from '../stores/simulation'

const networkStore = useNetworkStore()
const simulationStore = useSimulationStore()

const leakNode = ref('J5')
const leakFlowLps = ref(15)
const noiseStddev = ref(0.1)
const loading = ref(false)

const junctionNodes = computed(() =>
  networkStore.nodes.filter(n => n.type === 'junction')
)

const probabilities = computed(() =>
  simulationStore.leakResult?.probabilities || {}
)

const topResiduals = computed(() => {
  const res = simulationStore.leakResult?.residuals || {}
  return Object.fromEntries(
    Object.entries(res)
      .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
      .slice(0, 10)
  )
})

async function runDetection() {
  loading.value = true
  await simulationStore.detectLeaks({
    leak_node: leakNode.value,
    leak_flow: leakFlowLps.value / 1000,
    noise_stddev: noiseStddev.value
  })
  loading.value = false
}
</script>

<style scoped>
.leak-detection { height: calc(100vh - 88px); display: flex; flex-direction: column; gap: 12px; }

.controls {
  background: white; padding: 12px 16px; border-radius: 8px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
}
.controls h3 { font-size: 14px; white-space: nowrap; }
.control-row { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.control-row label { white-space: nowrap; color: #555; }
.control-row select, .control-row input {
  padding: 4px 8px; border: 1px solid #ddd; border-radius: 4px; font-size: 12px; width: 70px;
}

.btn { padding: 8px 16px; border: none; border-radius: 6px; font-size: 13px; cursor: pointer; font-weight: 500; }
.btn-primary { background: #4361ee; color: white; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.content-grid { flex: 1; display: grid; grid-template-columns: 1fr 350px; gap: 12px; min-height: 0; }
.map-panel { background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.08); }
.results-panel { background: white; border-radius: 8px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); overflow-y: auto; }

.results-panel h4 { font-size: 13px; margin: 12px 0 6px; color: #333; }
.injected { font-size: 12px; color: #e63946; background: #ffe8e8; padding: 4px 8px; border-radius: 4px; }
.hint { color: #888; font-size: 13px; }

.leak-table, .residual-table { font-size: 12px; }
.leak-row { display: flex; align-items: center; gap: 8px; padding: 4px 0; }
.leak-row.highlight { background: #fff3e0; border-radius: 4px; padding: 4px; }
.node-id { width: 30px; font-weight: 600; }
.prob-bar-container { flex: 1; height: 12px; background: #f0f0f0; border-radius: 6px; overflow: hidden; }
.prob-bar { height: 100%; background: linear-gradient(90deg, #4361ee, #f72585); border-radius: 6px; transition: width 0.3s; }
.prob-value { width: 45px; text-align: right; color: #4361ee; font-weight: 500; }

.residual-row { display: flex; justify-content: space-between; padding: 2px 0; border-bottom: 1px solid #f5f5f5; }
.negative { color: #e63946; }
</style>
