<template>
  <div class="scenario-panel">
    <h3>压力管理方案配置</h3>

    <div class="control-group">
      <label>PRV1 设定值 (老旧区):</label>
      <input type="range" v-model.number="prv1Setting" :min="20" :max="70" step="1" />
      <span class="value">{{ prv1Setting }}m</span>
    </div>

    <div class="control-group">
      <label>PRV2 设定值 (老化环路):</label>
      <input type="range" v-model.number="prv2Setting" :min="20" :max="70" step="1" />
      <span class="value">{{ prv2Setting }}m</span>
    </div>

    <div class="control-group">
      <label>水泵 PUMP1 转速比:</label>
      <input type="range" v-model.number="pumpSpeed" :min="0.3" :max="1.2" step="0.05" />
      <span class="value">{{ pumpSpeed.toFixed(2) }}</span>
    </div>

    <div class="actions">
      <button @click="addScenario" class="btn btn-primary">添加方案</button>
      <button @click="runComparison" class="btn btn-success" :disabled="scenarios.length < 1">
        对比分析 ({{ scenarios.length }}个方案)
      </button>
      <button @click="clearAll" class="btn btn-secondary">清空</button>
    </div>

    <div class="scenario-list" v-if="scenarios.length">
      <div v-for="(s, i) in scenarios" :key="i" class="scenario-item">
        <span>方案{{ i + 1 }}: PRV1={{ s.valve_settings.PRV1 }}m, PRV2={{ s.valve_settings.PRV2 }}m, 泵速={{ s.pump_speeds.PUMP1 }}</span>
        <button @click="removeScenario(i)" class="btn-remove">×</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const emit = defineEmits(['compare', 'clear'])

const prv1Setting = ref(65)
const prv2Setting = ref(60)
const pumpSpeed = ref(1.0)
const scenarios = ref([])

function addScenario() {
  scenarios.value.push({
    valve_settings: { PRV1: prv1Setting.value, PRV2: prv2Setting.value },
    pump_speeds: { PUMP1: pumpSpeed.value }
  })
}

function removeScenario(idx) {
  scenarios.value.splice(idx, 1)
}

function runComparison() {
  emit('compare', scenarios.value)
}

function clearAll() {
  scenarios.value = []
  emit('clear')
}
</script>

<style scoped>
.scenario-panel {
  background: white;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}

.scenario-panel h3 {
  font-size: 14px;
  margin-bottom: 16px;
  color: #333;
}

.control-group {
  margin-bottom: 12px;
}

.control-group label {
  display: block;
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}

.control-group input[type="range"] {
  width: calc(100% - 50px);
  vertical-align: middle;
}

.value {
  display: inline-block;
  width: 44px;
  text-align: right;
  font-size: 13px;
  font-weight: 600;
  color: #4361ee;
}

.actions {
  display: flex;
  gap: 8px;
  margin-top: 16px;
  flex-wrap: wrap;
}

.btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
  font-weight: 500;
}

.btn-primary { background: #4361ee; color: white; }
.btn-success { background: #06d6a0; color: white; }
.btn-secondary { background: #e0e0e0; color: #333; }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }

.scenario-list {
  margin-top: 12px;
  border-top: 1px solid #eee;
  padding-top: 8px;
}

.scenario-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  padding: 4px 0;
  color: #555;
}

.btn-remove {
  background: none;
  border: none;
  color: #e63946;
  font-size: 16px;
  cursor: pointer;
}
</style>
