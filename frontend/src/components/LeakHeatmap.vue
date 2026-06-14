<template>
  <div class="heatmap-overlay" ref="mapContainer"></div>
</template>

<script setup>
import { ref, onMounted, watch, onUnmounted } from 'vue'
import L from 'leaflet'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  probabilities: { type: Object, default: () => ({}) },
  pipes: { type: Array, default: () => [] }
})

const mapContainer = ref(null)
let map = null
let pipeLayer = null
let heatCanvas = null

onMounted(() => {
  map = L.map(mapContainer.value).setView([40.715, -74.005], 15)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19
  }).addTo(map)

  pipeLayer = L.layerGroup().addTo(map)
  createHeatCanvasLayer()
  renderHeatmap()
})

onUnmounted(() => {
  if (map) map.remove()
})

watch(() => [props.probabilities, props.nodes], renderHeatmap, { deep: true })

function createHeatCanvasLayer() {
  const HeatCanvasLayer = L.Layer.extend({
    onAdd(map) {
      this._map = map
      this._canvas = L.DomUtil.create('canvas', 'leaflet-heat-canvas')
      this._canvas.style.position = 'absolute'
      this._canvas.style.pointerEvents = 'none'
      map.getPanes().overlayPane.appendChild(this._canvas)
      map.on('moveend zoomend resize', this._redraw, this)
    },
    onRemove(map) {
      map.getPanes().overlayPane.removeChild(this._canvas)
      map.off('moveend zoomend resize', this._redraw, this)
    },
    setData(data) {
      this._data = data
      if (this._map) this._redraw()
    },
    _redraw() {
      if (!this._data || !this._data.length || !this._map) return
      const map = this._map
      const size = map.getSize()

      this._canvas.width = size.x
      this._canvas.height = size.y

      // Position canvas to cover the map pane
      const mapPanePos = map.getPanes().mapPane.getBoundingClientRect()
      const containerPos = map.getContainer().getBoundingClientRect()
      this._canvas.style.left = (mapPanePos.left - containerPos.left) + 'px'
      this._canvas.style.top = (mapPanePos.top - containerPos.top) + 'px'
      this._canvas.style.transform = ''

      const ctx = this._canvas.getContext('2d')
      ctx.clearRect(0, 0, size.x, size.y)

      // Convert data points to pixel coordinates
      const points = this._data.map(d => ({
        px: map.latLngToContainerPoint(d.point),
        intensity: d.intensity
      }))

      // IDW interpolation on a grid for continuous coverage
      const step = 6  // pixel step for grid (lower = smoother but slower)
      const imageData = ctx.createImageData(size.x, size.y)
      const pixels = imageData.data

      // IDW power parameter — higher = more local influence
      const power = 2.5
      // Influence radius in pixels — ensures coverage even in sparse areas
      const maxInfluenceRadius = Math.max(size.x, size.y) * 0.6

      for (let y = 0; y < size.y; y += step) {
        for (let x = 0; x < size.x; x += step) {
          let numerator = 0
          let denominator = 0

          for (const p of points) {
            const dx = x - p.px.x
            const dy = y - p.px.y
            const dist = Math.sqrt(dx * dx + dy * dy)

            if (dist < 1) {
              // Exactly on a data point
              numerator = p.intensity
              denominator = 1
              break
            }

            if (dist > maxInfluenceRadius) continue

            const weight = 1.0 / Math.pow(dist, power)
            numerator += weight * p.intensity
            denominator += weight
          }

          if (denominator === 0) continue

          const value = numerator / denominator
          if (value < 0.01) continue

          // Color ramp: low=green-transparent, mid=yellow, high=red
          const t = Math.min(1, value)
          let r, g, b, a

          if (t < 0.25) {
            // Very low: faint green-yellow
            const s = t / 0.25
            r = Math.round(100 * s)
            g = Math.round(200 * s)
            b = 0
            a = Math.round(40 * s)
          } else if (t < 0.5) {
            // Low-mid: yellow
            const s = (t - 0.25) / 0.25
            r = Math.round(100 + 155 * s)
            g = Math.round(200 - 50 * s)
            b = 0
            a = Math.round(40 + 80 * s)
          } else if (t < 0.75) {
            // Mid-high: orange
            const s = (t - 0.5) / 0.25
            r = 255
            g = Math.round(150 - 100 * s)
            b = 0
            a = Math.round(120 + 60 * s)
          } else {
            // High: red
            const s = (t - 0.75) / 0.25
            r = 255
            g = Math.round(50 - 50 * s)
            b = 0
            a = Math.round(180 + 55 * s)
          }

          // Fill the step x step block
          for (let sy = 0; sy < step && (y + sy) < size.y; sy++) {
            for (let sx = 0; sx < step && (x + sx) < size.x; sx++) {
              const idx = ((y + sy) * size.x + (x + sx)) * 4
              // Alpha compositing: blend with existing (for overlapping draws)
              pixels[idx] = r
              pixels[idx + 1] = g
              pixels[idx + 2] = b
              pixels[idx + 3] = a
            }
          }
        }
      }

      ctx.putImageData(imageData, 0, 0)

      // Apply Gaussian-like smoothing via a second pass with slight blur
      ctx.globalAlpha = 0.6
      ctx.filter = 'blur(4px)'
      ctx.drawImage(this._canvas, 0, 0)
      ctx.filter = 'none'
      ctx.globalAlpha = 1.0
    }
  })

  heatCanvas = new HeatCanvasLayer()
  heatCanvas.addTo(map)
}

function renderHeatmap() {
  if (!map || !props.nodes.length) return

  pipeLayer.clearLayers()

  const nodeMap = {}
  props.nodes.forEach(n => { nodeMap[n.id] = n })

  // Draw pipes as semi-transparent background
  props.pipes.forEach(pipe => {
    const start = nodeMap[pipe.start_node]
    const end = nodeMap[pipe.end_node]
    if (!start || !end) return
    L.polyline(
      [[start.coordinates[0], start.coordinates[1]], [end.coordinates[0], end.coordinates[1]]],
      { color: '#333', weight: 2, opacity: 0.5 }
    ).addTo(pipeLayer)
  })

  // Build heat data — include pipe midpoints for denser coverage
  const maxProb = Math.max(...Object.values(props.probabilities), 0.001)
  const heatData = []

  // Node data points
  props.nodes.forEach(node => {
    const prob = props.probabilities[node.id] || 0
    const intensity = prob / maxProb
    if (intensity < 0.001) return
    heatData.push({
      point: L.latLng(node.coordinates[0], node.coordinates[1]),
      intensity
    })
  })

  // Add interpolated midpoints along pipes for denser spatial coverage
  props.pipes.forEach(pipe => {
    const start = nodeMap[pipe.start_node]
    const end = nodeMap[pipe.end_node]
    if (!start || !end) return

    const probStart = props.probabilities[pipe.start_node] || 0
    const probEnd = props.probabilities[pipe.end_node] || 0
    const avgProb = (probStart + probEnd) / 2
    if (avgProb < 0.0001) return

    const intensity = avgProb / maxProb
    // Add midpoint
    const midLat = (start.coordinates[0] + end.coordinates[0]) / 2
    const midLng = (start.coordinates[1] + end.coordinates[1]) / 2
    heatData.push({
      point: L.latLng(midLat, midLng),
      intensity
    })
  })

  if (heatCanvas) {
    heatCanvas.setData(heatData)
  }

  // Add node markers with tooltips for high-probability nodes
  props.nodes.forEach(node => {
    const prob = props.probabilities[node.id] || 0
    if (prob / maxProb < 0.25) return
    const marker = L.circleMarker(
      [node.coordinates[0], node.coordinates[1]],
      { radius: 4, fillColor: '#fff', fillOpacity: 0.9, color: '#333', weight: 1 }
    )
    marker.bindPopup(`<b>节点 ${node.id}</b><br>漏损概率: <b>${(prob * 100).toFixed(1)}%</b>`)
    marker.bindTooltip(`${node.id}: ${(prob * 100).toFixed(1)}%`, { permanent: false, direction: 'top' })
    pipeLayer.addLayer(marker)
  })

  if (props.nodes.length) {
    const bounds = props.nodes.map(n => [n.coordinates[0], n.coordinates[1]])
    map.fitBounds(bounds, { padding: [30, 30] })
  }
}
</script>

<style scoped>
.heatmap-overlay {
  width: 100%;
  height: 100%;
  min-height: 400px;
  border-radius: 8px;
  overflow: hidden;
}
</style>
