import { defineStore } from 'pinia'
import api from '../api/client'

export const useSimulationStore = defineStore('simulation', {
  state: () => ({
    leakResult: null,
    scenarioResults: [],
    baselineResult: null,
    loading: false,
    error: null
  }),

  actions: {
    async detectLeaks(params = {}) {
      this.loading = true
      try {
        const { data } = await api.detectLeaks(params)
        this.leakResult = data
        this.error = null
        return data
      } catch (e) {
        this.error = e.message
        return null
      } finally {
        this.loading = false
      }
    },

    async runScenario(params) {
      this.loading = true
      try {
        const { data } = await api.runScenario(params)
        this.scenarioResults.push(data)
        this.error = null
        return data
      } catch (e) {
        this.error = e.message
        return null
      } finally {
        this.loading = false
      }
    },

    async compareScenarios(scenarios) {
      this.loading = true
      try {
        const { data } = await api.compareScenarios(scenarios)
        this.baselineResult = data.baseline
        this.scenarioResults = data.scenarios
        this.error = null
        return data
      } catch (e) {
        this.error = e.message
        return null
      } finally {
        this.loading = false
      }
    },

    clearScenarios() {
      this.scenarioResults = []
      this.baselineResult = null
    }
  }
})
