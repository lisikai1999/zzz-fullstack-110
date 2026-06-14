<template>
  <div class="upload-panel">
    <div class="upload-area" @dragover.prevent @drop.prevent="handleDrop" @click="triggerUpload">
      <input ref="fileInput" type="file" accept=".json" @change="handleFile" hidden />
      <p>点击或拖拽 JSON 文件上传管网数据</p>
    </div>
    <p v-if="status" :class="['status', statusType]">{{ status }}</p>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useNetworkStore } from '../stores/network'

const networkStore = useNetworkStore()
const fileInput = ref(null)
const status = ref('')
const statusType = ref('info')

function triggerUpload() {
  fileInput.value.click()
}

async function handleFile(e) {
  const file = e.target.files[0]
  if (file) await upload(file)
}

function handleDrop(e) {
  const file = e.dataTransfer.files[0]
  if (file) upload(file)
}

async function upload(file) {
  if (!file.name.endsWith('.json')) {
    status.value = '请上传 JSON 格式文件'
    statusType.value = 'error'
    return
  }
  status.value = '上传中...'
  statusType.value = 'info'

  await networkStore.uploadNetwork(file)

  if (networkStore.error) {
    status.value = `上传失败: ${networkStore.error}`
    statusType.value = 'error'
  } else {
    status.value = '管网数据加载成功'
    statusType.value = 'success'
  }
}
</script>

<style scoped>
.upload-panel { margin-bottom: 12px; }

.upload-area {
  border: 2px dashed #ccc;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.2s;
}

.upload-area:hover { border-color: #4361ee; }
.upload-area p { color: #888; font-size: 13px; }

.status { font-size: 12px; margin-top: 8px; padding: 4px 8px; border-radius: 4px; }
.info { color: #4361ee; background: #e8edff; }
.error { color: #e63946; background: #ffe0e0; }
.success { color: #06d6a0; background: #e0fff5; }
</style>
