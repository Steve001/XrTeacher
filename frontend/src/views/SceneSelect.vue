<template>
  <div class="max-w-6xl mx-auto">
    <a-page-header
      title="选择场景"
      :sub-title="topic ? `课题：${topic.name}` : ''"
      @back="$router.push('/')"
    />

    <p class="text-gray-500 mb-6">为「{{ topic?.name }}」选择一个沉浸式场景，AI 将在此场景中生成课程视频</p>

    <div v-if="loading" class="flex justify-center py-12">
      <a-spin size="large" />
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
      <SceneCard
        v-for="scene in scenes"
        :key="scene.id"
        :scene="scene"
        :selected="selectedScene?.id === scene.id"
        @select="selectedScene = scene"
      />
    </div>

    <div class="mt-8 text-center">
      <a-button
        type="primary"
        size="large"
        :disabled="!selectedScene"
        :loading="creating"
        @click="createCourse"
      >
        创建课程
      </a-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useCourseStore } from '../stores/course'
import SceneCard from '../components/SceneCard.vue'

const route = useRoute()
const router = useRouter()
const store = useCourseStore()

const loading = ref(true)
const creating = ref(false)
const topic = ref(null)
const scenes = ref([])
const selectedScene = ref(null)

onMounted(async () => {
  try {
    const topicId = parseInt(route.params.topicId)
    await Promise.all([store.fetchTopics(), store.fetchScenes()])
    topic.value = store.topics.find((t) => t.id === topicId)
    scenes.value = store.scenes
  } finally {
    loading.value = false
  }
})

async function createCourse() {
  if (!topic.value || !selectedScene.value) return
  creating.value = true
  try {
    const course = await store.createCourse(
      topic.value.id,
      selectedScene.value.id,
      `${topic.value.name} - ${selectedScene.value.name}`
    )
    router.push(`/course/${course.id}`)
  } finally {
    creating.value = false
  }
}
</script>
