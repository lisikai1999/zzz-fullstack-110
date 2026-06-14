<template>
  <div class="dashboard">
    <div class="top-bar">
      <NetworkUpload />
      <div class="actions">
        <button @click="solveNetwork" :disabled="loading" class="btn btn-primary">
          {{ loading ? '求解中...' : '水力计算' }}
        </button>
        <button @click="validateSolver" class="btn btn-secondary">验证求解器</button>
      </div>
      <div v-if="validation" class="validation-result" :class="{ pass: validation.pass }">
        解析解: {{ validation.analytical_headloss?.toFixed(4) }}m |
        数值解: {{ validation.solver_headloss?.toFixed(4) }}m |
        偏差: {{ validation.deviation_pct?.toFixed(4) }}% |
        {{ validation.pass ? '✓ 通过' : '✗ 未通过' }}
      </div>
    </div>

    <!-- Leakage KPI Banner -->
    <div v-if="leakage" class="kpi-banner">
      <div class="kpi-card kpi-danger">
        <div class="kpi-value">{{ leakage.leakage_rate_pct.toFixed(1) }}%</div>
        <div class="kpi-label">管网漏损率</div>
        <div class="kpi-sub" v-if="leakage.leakage_rate_pct > 20">超标 (>20%)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{{ leakage.leakage_volume_m3h.toFixed(1) }}</div>
        <div class="kpi-label">漏损量 (m³/h)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{{ leakage.total_supply_m3h.toFixed(1) }}</div>
        <div class="kpi-label">总供水量 (m³/h)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{{ leakage.total_demand_m3h.toFixed(1) }}</div>
        <div class="kpi-label">有效用水 (m³/h)</div>
      </div>
    </div>

    <div class="content-grid">
      <div class="map-panel">
        <NetworkMap
          :nodes="networkStore.nodes"
          :pipes="networkStore.pipes"
          :pumps="networkStore.pumps"
          :prvs="networkStore.prvs"
          :solver-result="networkStore.solverResult"
        />
      </div>
      <div class="info-panel">
        <div class="stats" v-if="networkStore.solverResult">
          <h3>求解结果</h3>
          <p>迭代次数: {{ networkStore.solverResult.iterations }}</p>
          <p>收敛: {{ networkStore.solverResult.converged ? '是' : '否' }}</p>
          <p>残差: {{ networkStore.solverResult.max_residual?.toFixed(6) }}</p>
          <h4>节点压力 (m)</h4>
          <div class="pressure-table">
            <div v-for="(node, id) in junctionNodes" :key="id" class="pressure-row">
              <span>{{ id }}</span>
              <span class="pressure-value">{{ node.pressure?.toFixed(2) }}</span>
            </div>
          </div>
        </div>
        <div class="stats" v-else>
          <p>点击"水力计算"开始求解管网</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import NetworkMap from '../components/NetworkMap.vue'
import NetworkUpload from '../components/NetworkUpload.vue'
import { useNetworkStore } from '../stores/network'
import api from '../api/client'

const networkStore = useNetworkStore()
const loading = ref(false)
const validation = ref(null)
const leakage = ref(null)

const junctionNodes = computed(() => {
  if (!networkStore.solverResult) return {}
  const nodes = {}
  Object.entries(networkStore.solverResult.nodes || {}).forEach(([id, n]) => {
    if (n.type === 'junction') nodes[id] = n
  })
  return nodes
})

async function solveNetwork() {
  loading.value = true
  await networkStore.solve()
  if (networkStore.solverResult?.leakage) {
    leakage.value = networkStore.solverResult.leakage
  }
  loading.value = false
}

async function validateSolver() {
  try {
    const { data } = await api.validate()
    validation.value = data
  } catch (e) {
    validation.value = { pass: false, error: e.message }
  }
}
</script>

<style scoped>
.dashboard { height: calc(100vh - 88px); display: flex; flex-direction: column; gap: 12px; }

.top-bar {
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
  background: white; padding: 12px; border-radius: 8px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}

.actions { display: flex; gap: 8px; }

.btn {
  padding: 8px 16px; border: none; border-radius: 6px;
  font-size: 13px; cursor: pointer; font-weight: 500;
}
.btn-primary { background: #4361ee; color: white; }
.btn-secondary { background: #e0e0e0; color: #333; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.validation-result {
  font-size: 12px; padding: 6px 12px; border-radius: 4px;
  background: #ffe0e0; color: #e63946;
}
.validation-result.pass { background: #e0fff5; color: #06d6a0; }

/* Leakage KPI Banner */
.kpi-banner {
  display: flex; gap: 12px; flex-wrap: wrap;
}

.kpi-card {
  flex: 1;
  min-width: 140px;
  background: white;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  text-align: center;
}

.kpi-danger {
  background: linear-gradient(135deg, #ff6b6b, #ee5a24);
  color: white;
  box-shadow: 0 4px 12px rgba(238, 90, 36, 0.3);
}

.kpi-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.kpi-label {
  font-size: 12px;
  margin-top: 4px;
  opacity: 0.8;
}

.kpi-sub {
  font-size: 11px;
  margin-top: 4px;
  padding: 2px 8px;
  background: rgba(255,255,255,0.25);
  border-radius: 10px;
  display: inline-block;
  font-weight: 500;
}

.content-grid { flex: 1; display: grid; grid-template-columns: 1fr 300px; gap: 12px; min-height: 0; }

.map-panel {
  background: white; border-radius: 8px; overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}

.info-panel {
  background: white; border-radius: 8px; padding: 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08); overflow-y: auto;
}

.stats h3 { font-size: 14px; margin-bottom: 8px; }
.stats h4 { font-size: 13px; margin-top: 12px; margin-bottom: 4px; }
.stats p { font-size: 12px; color: #555; margin-bottom: 4px; }

.pressure-table { max-height: 300px; overflow-y: auto; }
.pressure-row {
  display: flex; justify-content: space-between;
  padding: 2px 0; font-size: 12px; border-bottom: 1px solid #f0f0f0;
}
.pressure-value { font-weight: 600; color: #4361ee; }
</style>
