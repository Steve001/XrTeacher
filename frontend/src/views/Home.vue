<template>
  <div class="max-w-6xl mx-auto">
    <!-- Hero Section -->
    <div class="text-center py-12 mb-8">
      <h1 class="text-4xl font-bold text-gray-800 mb-4">
        创建沉浸式教学课程
      </h1>
      <p class="text-lg text-gray-500 max-w-2xl mx-auto">
        选择课题和场景，AI 自动生成第一人称视角的沉浸式视频课程
      </p>
    </div>

    <!-- Existing Courses -->
    <div v-if="courses.length" class="mb-12">
      <h2 class="text-xl font-semibold text-gray-700 mb-4">我的课程</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <a-card
          v-for="course in courses"
          :key="course.id"
          hoverable
          class="cursor-pointer"
          @click="$router.push(`/course/${course.id}`)"
        >
          <template #title>
            <div class="flex items-center justify-between">
              <span>{{ course.title }}</span>
              <a-tag :color="statusColor(course.status)">{{ statusText(course.status) }}</a-tag>
            </div>
          </template>
          <p class="text-gray-500 text-sm">
            {{ course.topic?.name }} · {{ course.scene?.name }}
          </p>
          <p class="text-gray-400 text-xs mt-2">
            {{ course.nodes?.length || 0 }} 个节点
          </p>
        </a-card>
      </div>
    </div>

    <!-- Topic Selection -->
    <div>
      <h2 class="text-xl font-semibold text-gray-700 mb-4">选择课题开始创建</h2>
      <div v-if="loading" class="flex justify-center py-12">
        <a-spin size="large" />
      </div>
      <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <TopicCard
          v-for="topic in topics"
          :key="topic.id"
          :topic="topic"
          @select="goToSceneSelect(topic.id)"
        />
        <!-- Create Custom Topic -->
        <a-card hoverable class="border-dashed border-2 flex items-center justify-center min-h-[200px]" @click="showCreateTopic = true">
          <div class="text-center text-gray-400">
            <plus-outlined class="text-3xl mb-2" />
            <p>自定义课题</p>
          </div>
        </a-card>
      </div>
    </div>

    <!-- Create Topic Modal -->
    <a-modal v-model:open="showCreateTopic" title="创建自定义课题" @ok="createCustomTopic">
      <a-form layout="vertical">
        <a-form-item label="课题名称" required>
          <a-input v-model:value="newTopic.name" placeholder="例如：唐宋八大家" />
        </a-form-item>
        <a-form-item label="课题描述">
          <a-textarea v-model:value="newTopic.description" placeholder="简要描述这个课题的内容" :rows="3" />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { PlusOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import { useCourseStore } from '../stores/course'
import { createTopic } from '../api'
import TopicCard from '../components/TopicCard.vue'

const router = useRouter()
const store = useCourseStore()

const loading = ref(true)
const topics = ref([])
const courses = ref([])
const showCreateTopic = ref(false)
const newTopic = ref({ name: '', description: '' })

onMounted(async () => {
  try {
    await Promise.all([store.fetchTopics(), store.fetchCourses()])
    topics.value = store.topics
    courses.value = store.courses
  } finally {
    loading.value = false
  }
})

function goToSceneSelect(topicId) {
  router.push(`/scene-select/${topicId}`)
}

async function createCustomTopic() {
  if (!newTopic.value.name.trim()) {
    message.warning('请输入课题名称')
    return
  }
  const { data } = await createTopic(newTopic.value)
  topics.value.push(data)
  showCreateTopic.value = false
  newTopic.value = { name: '', description: '' }
  message.success('课题创建成功')
  router.push(`/scene-select/${data.id}`)
}

function statusColor(status) {
  const map = { draft: 'default', generating: 'processing', ready: 'success' }
  return map[status] || 'default'
}

function statusText(status) {
  const map = { draft: '草稿', generating: '生成中', ready: '已完成' }
  return map[status] || status
}
</script>
