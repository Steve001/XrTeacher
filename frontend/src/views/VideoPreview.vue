<template>
  <div class="max-w-5xl mx-auto">
    <a-page-header
      :title="`${course?.title || ''} - 视频预览`"
      @back="$router.push(`/course/${courseId}`)"
    >
      <template #extra>
        <a-button
          type="primary"
          :loading="generating"
          :disabled="hasActiveTask"
          @click="generateVideo"
        >
          {{ hasActiveTask ? '生成中...' : '开始生成视频' }}
        </a-button>
      </template>
    </a-page-header>

    <div v-if="loading" class="flex justify-center py-12">
      <a-spin size="large" />
    </div>

    <div v-else class="space-y-6">
      <!-- Progress -->
      <a-card v-if="activeTask">
        <div class="text-center py-6">
          <a-progress
            type="circle"
            :percent="activeTask.progress"
            :status="progressStatus"
          />
          <p class="mt-4 text-gray-600">{{ statusText }}</p>
          <p v-if="activeTask.error_message" class="text-red-500 mt-2">
            {{ activeTask.error_message }}
          </p>
        </div>
      </a-card>

      <!-- Video Player -->
      <a-card v-if="activeTask?.video_url" title="课程视频">
        <VideoPlayer :src="activeTask.video_url" />
        <div class="mt-4">
          <a-button type="primary" @click="downloadVideo">
            下载视频
          </a-button>
        </div>
      </a-card>

      <!-- Course Nodes Overview -->
      <a-card title="课程节点概览">
        <a-steps direction="vertical" :current="nodes.length" size="small">
          <a-step
            v-for="(node, index) in nodes"
            :key="node.id"
            :title="node.title"
            :description="node.content ? node.content.substring(0, 80) + '...' : '无内容'"
          />
        </a-steps>
      </a-card>

      <!-- Task History -->
      <a-card v-if="tasks.length" title="生成记录">
        <a-table
          :data-source="tasks"
          :columns="taskColumns"
          :pagination="false"
          size="small"
          row-key="id"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'status'">
              <a-tag :color="taskStatusColor(record.status)">
                {{ taskStatusText(record.status) }}
              </a-tag>
            </template>
            <template v-if="column.key === 'progress'">
              <a-progress :percent="record.progress" size="small" />
            </template>
          </template>
        </a-table>
      </a-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { message } from 'ant-design-vue'
import { getCourse, startVideoGeneration, getVideoTask, getCourseVideoTasks } from '../api'
import VideoPlayer from '../components/VideoPlayer.vue'

const route = useRoute()
const courseId = parseInt(route.params.courseId)

const loading = ref(true)
const generating = ref(false)
const course = ref(null)
const nodes = ref([])
const tasks = ref([])
const activeTask = ref(null)
let pollTimer = null

const taskColumns = [
  { title: '任务ID', dataIndex: 'id', key: 'id', width: 80 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 100 },
  { title: '进度', dataIndex: 'progress', key: 'progress', width: 200 },
  { title: '创建时间', dataIndex: 'created_at', key: 'created_at' },
]

const hasActiveTask = computed(() =>
  activeTask.value &&
  ['pending', 'processing'].includes(activeTask.value.status)
)

const progressStatus = computed(() => {
  if (!activeTask.value) return 'normal'
  if (activeTask.value.status === 'completed') return 'success'
  if (activeTask.value.status === 'failed') return 'exception'
  return 'active'
})

const statusText = computed(() => {
  if (!activeTask.value) return ''
  const map = {
    pending: '等待中...',
    processing: `正在生成视频... ${activeTask.value.progress}%`,
    completed: '视频生成完成！',
    failed: `生成失败: ${activeTask.value.error_message || '未知错误'}`,
  }
  return map[activeTask.value.status] || ''
})

onMounted(async () => {
  try {
    const { data } = await getCourse(courseId)
    course.value = data
    nodes.value = flattenNodes(data.nodes || [])

    const { data: taskData } = await getCourseVideoTasks(courseId)
    tasks.value = taskData
    if (taskData.length) {
      activeTask.value = taskData[0]
      if (['pending', 'processing'].includes(activeTask.value.status)) {
        startPolling()
      }
    }
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  stopPolling()
})

function flattenNodes(nodeList, result = []) {
  for (const n of nodeList) {
    result.push(n)
    if (n.children?.length) flattenNodes(n.children, result)
  }
  return result
}

async function generateVideo() {
  generating.value = true
  try {
    const { data } = await startVideoGeneration(courseId)
    activeTask.value = data
    tasks.value.unshift(data)
    startPolling()
    message.success('视频生成任务已启动')
  } catch (e) {
    message.error('启动视频生成失败')
  } finally {
    generating.value = false
  }
}

function startPolling() {
  pollTimer = setInterval(async () => {
    if (!activeTask.value) return
    const { data } = await getVideoTask(activeTask.value.id)
    activeTask.value = data
    // Update in tasks list too
    const idx = tasks.value.findIndex((t) => t.id === data.id)
    if (idx !== -1) tasks.value[idx] = data

    if (['completed', 'failed'].includes(data.status)) {
      stopPolling()
      if (data.status === 'completed') {
        message.success('视频生成完成！')
      }
    }
  }, 5000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

function downloadVideo() {
  if (activeTask.value?.video_url) {
    window.open(activeTask.value.video_url, '_blank')
  }
}

function taskStatusColor(status) {
  const map = { pending: 'default', processing: 'blue', completed: 'green', failed: 'red' }
  return map[status] || 'default'
}

function taskStatusText(status) {
  const map = { pending: '等待中', processing: '处理中', completed: '已完成', failed: '失败' }
  return map[status] || status
}
</script>
