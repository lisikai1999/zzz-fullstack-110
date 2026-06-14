<template>
  <div class="chart-container">
    <v-chart :option="chartOption" autoresize style="height: 100%; width: 100%" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, DataZoomComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, BarChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, CanvasRenderer])

const props = defineProps({
  baseline: { type: Object, default: null },
  scenarios: { type: Array, default: () => [] },
  title: { type: String, default: '压力分布对比' }
})

const chartOption = computed(() => {
  if (!props.baseline && !props.scenarios.length) {
    return { title: { text: '暂无数据', left: 'center', top: 'center' } }
  }

  const nodeIds = props.baseline
    ? Object.keys(props.baseline.pressures || {}).sort()
    : Object.keys(props.scenarios[0]?.pressures || {}).sort()

  const series = []

  if (props.baseline) {
    series.push({
      name: '基线方案',
      type: 'line',
      data: nodeIds.map(id => props.baseline.pressures[id]?.toFixed(2) || 0),
      lineStyle: { width: 2, type: 'dashed' },
      itemStyle: { color: '#666' }
    })
  }

  const colors = ['#4361ee', '#f72585', '#4cc9f0', '#7209b7']
  props.scenarios.forEach((scenario, idx) => {
    const name = scenario.config
      ? `方案${idx + 1} (减漏${scenario.leakage_reduction_pct?.toFixed(1)}%)`
      : `方案${idx + 1}`
    series.push({
      name,
      type: 'line',
      data: nodeIds.map(id => scenario.pressures?.[id]?.toFixed(2) || 0),
      lineStyle: { width: 2 },
      itemStyle: { color: colors[idx % colors.length] }
    })
  })

  return {
    title: { text: props.title, left: 'center', textStyle: { fontSize: 14 } },
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        let html = `<b>${params[0].axisValue}</b><br>`
        params.forEach(p => {
          html += `${p.marker} ${p.seriesName}: ${p.value} m<br>`
        })
        return html
      }
    },
    legend: { bottom: 0, textStyle: { fontSize: 11 } },
    grid: { left: 50, right: 20, top: 40, bottom: 40 },
    xAxis: {
      type: 'category',
      data: nodeIds,
      axisLabel: { rotate: 45, fontSize: 10 }
    },
    yAxis: {
      type: 'value',
      name: '压力 (m)',
      nameTextStyle: { fontSize: 11 }
    },
    dataZoom: [{ type: 'inside' }],
    series
  }
})
</script>

<style scoped>
.chart-container {
  width: 100%;
  height: 100%;
  min-height: 300px;
}
</style>
