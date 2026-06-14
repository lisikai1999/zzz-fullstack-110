import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

export default {
  getNetwork() {
    return api.get('/network')
  },
  loadDemo() {
    return api.post('/network/demo')
  },
  uploadNetwork(file) {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/network/upload', formData)
  },
  solve(params = {}) {
    return api.post('/solve', params)
  },
  validate() {
    return api.get('/validate')
  },
  detectLeaks(params = {}) {
    return api.post('/leak/detect', params)
  },
  simulateLeak(params) {
    return api.post('/leak/simulate', params)
  },
  runScenario(params) {
    return api.post('/pressure/scenario', params)
  },
  compareScenarios(scenarios) {
    return api.post('/pressure/compare', { scenarios })
  }
}
