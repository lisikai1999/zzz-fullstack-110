import { defineStore } from 'pinia'
import api from '../api/client'

export const useNetworkStore = defineStore('network', {
  state: () => ({
    network: null,
    solverResult: null,
    loading: false,
    error: null
  }),

  getters: {
    nodes: (state) => state.network?.nodes || [],
    pipes: (state) => state.network?.pipes || [],
    pumps: (state) => state.network?.pumps || [],
    prvs: (state) => state.network?.prvs || []
  },

  actions: {
    async loadDemo() {
      this.loading = true
      try {
        await api.loadDemo()
        const { data } = await api.getNetwork()
        this.network = data
        this.error = null
      } catch (e) {
        this.error = e.message
      } finally {
        this.loading = false
      }
    },

    async uploadNetwork(file) {
      this.loading = true
      try {
        await api.uploadNetwork(file)
        const { data } = await api.getNetwork()
        this.network = data
        this.error = null
      } catch (e) {
        this.error = e.response?.data?.error || e.message
      } finally {
        this.loading = false
      }
    },

    async solve() {
      this.loading = true
      try {
        const { data } = await api.solve()
        this.solverResult = data
        this.error = null
        return data
      } catch (e) {
        this.error = e.message
        return null
      } finally {
        this.loading = false
      }
    }
  }
})
