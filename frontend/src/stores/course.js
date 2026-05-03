import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as api from '../api'

export const useCourseStore = defineStore('course', () => {
  const topics = ref([])
  const scenes = ref([])
  const currentCourse = ref(null)
  const courses = ref([])
  const loading = ref(false)

  async function fetchTopics() {
    const { data } = await api.getTopics()
    topics.value = data
  }

  async function fetchScenes() {
    const { data } = await api.getScenes()
    scenes.value = data
  }

  async function fetchCourses() {
    const { data } = await api.getCourses()
    courses.value = data
  }

  async function fetchCourse(id) {
    loading.value = true
    try {
      const { data } = await api.getCourse(id)
      currentCourse.value = data
      return data
    } finally {
      loading.value = false
    }
  }

  async function createCourse(topicId, sceneId, title) {
    const { data } = await api.createCourse({
      topic_id: topicId,
      scene_id: sceneId,
      title,
    })
    currentCourse.value = data
    return data
  }

  return {
    topics,
    scenes,
    currentCourse,
    courses,
    loading,
    fetchTopics,
    fetchScenes,
    fetchCourses,
    fetchCourse,
    createCourse,
  }
})
