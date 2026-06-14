<template>
  <div class="network-map" ref="mapContainer"></div>
</template>

<script setup>
import { ref, onMounted, watch, onUnmounted } from 'vue'
import L from 'leaflet'
import { pressureToColor } from '../utils/colorScale'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  pipes: { type: Array, default: () => [] },
  solverResult: { type: Object, default: null },
  pumps: { type: Array, default: () => [] },
  prvs: { type: Array, default: () => [] }
})

const mapContainer = ref(null)
let map = null
let pipeLayer = null
let nodeLayer = null

onMounted(() => {
  map = L.map(mapContainer.value).setView([40.715, -74.005], 15)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19
  }).addTo(map)

  pipeLayer = L.layerGroup().addTo(map)
  nodeLayer = L.layerGroup().addTo(map)

  renderNetwork()
})

onUnmounted(() => {
  if (map) map.remove()
})

watch(() => [props.nodes, props.pipes, props.solverResult], renderNetwork, { deep: true })

function renderNetwork() {
  if (!map || !props.nodes.length) return

  pipeLayer.clearLayers()
  nodeLayer.clearLayers()

  const nodeMap = {}
  props.nodes.forEach(n => { nodeMap[n.id] = n })

  const pressures = {}
  if (props.solverResult) {
    Object.values(props.solverResult.nodes || {}).forEach(n => {
      pressures[n.id] = n.pressure
    })
  }

  const allPressures = Object.values(pressures)
  const minP = allPressures.length ? Math.min(...allPressures) : 0
  const maxP = allPressures.length ? Math.max(...allPressures) : 80

  const pumpPipes = new Set((props.pumps || []).map(p => p.pipe_id))
  const prvPipes = new Set((props.prvs || []).map(p => p.pipe_id))

  props.pipes.forEach(pipe => {
    const start = nodeMap[pipe.start_node]
    const end = nodeMap[pipe.end_node]
    if (!start || !end) return

    const avgPressure = ((pressures[pipe.start_node] || 40) + (pressures[pipe.end_node] || 40)) / 2
    let color = pressureToColor(avgPressure, minP, maxP)
    let weight = 4
    let dashArray = null

    if (pumpPipes.has(pipe.id)) {
      weight = 6
    }
    if (prvPipes.has(pipe.id)) {
      dashArray = '8, 4'
    }

    const line = L.polyline(
      [[start.coordinates[0], start.coordinates[1]], [end.coordinates[0], end.coordinates[1]]],
      { color, weight, dashArray, opacity: 0.85 }
    )

    const flow = props.solverResult?.pipes?.[pipe.id]?.flow
    const velocity = props.solverResult?.pipes?.[pipe.id]?.velocity
    const headloss = props.solverResult?.pipes?.[pipe.id]?.headloss

    line.bindPopup(`
      <b>管段 ${pipe.id}</b><br>
      ${start.id} → ${end.id}<br>
      长度: ${pipe.length}m, 管径: ${(pipe.diameter * 1000).toFixed(0)}mm<br>
      ${flow != null ? `流量: ${(flow * 1000).toFixed(2)} L/s<br>` : ''}
      ${velocity != null ? `流速: ${velocity.toFixed(3)} m/s<br>` : ''}
      ${headloss != null ? `水头损失: ${headloss.toFixed(3)} m` : ''}
      ${pumpPipes.has(pipe.id) ? '<br><b>🔵 水泵</b>' : ''}
      ${prvPipes.has(pipe.id) ? '<br><b>🟡 减压阀</b>' : ''}
    `)

    pipeLayer.addLayer(line)
  })

  props.nodes.forEach(node => {
    const pressure = pressures[node.id]
    let radius = 5
    let fillColor = '#3388ff'

    if (node.type === 'reservoir') {
      radius = 10
      fillColor = '#0066cc'
    } else if (node.type === 'tank') {
      radius = 8
      fillColor = '#00aa55'
    } else if (pressure != null) {
      fillColor = pressureToColor(pressure, minP, maxP)
    }

    const marker = L.circleMarker(
      [node.coordinates[0], node.coordinates[1]],
      { radius, fillColor, fillOpacity: 0.9, color: '#333', weight: 1 }
    )

    marker.bindPopup(`
      <b>节点 ${node.id}</b> (${node.type === 'reservoir' ? '水库' : node.type === 'tank' ? '水塔' : '节点'})<br>
      高程: ${node.elevation} m<br>
      需水量: ${(node.demand * 1000).toFixed(1)} L/s<br>
      ${pressure != null ? `压力: ${pressure.toFixed(2)} m<br>水头: ${(pressures[node.id] + node.elevation).toFixed(2)} m` : ''}
    `)

    nodeLayer.addLayer(marker)
  })

  if (props.nodes.length) {
    const bounds = props.nodes.map(n => [n.coordinates[0], n.coordinates[1]])
    map.fitBounds(bounds, { padding: [30, 30] })
  }
}
</script>

<style scoped>
.network-map {
  width: 100%;
  height: 100%;
  min-height: 400px;
  border-radius: 8px;
  overflow: hidden;
}
</style>
