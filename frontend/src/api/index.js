import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

// Topics
export const getTopics = () => api.get('/topics/')
export const getTopic = (id) => api.get(`/topics/${id}`)
export const createTopic = (data) => api.post('/topics/', data)

// Scenes
export const getScenes = () => api.get('/scenes/')
export const getScene = (id) => api.get(`/scenes/${id}`)

// Courses
export const getCourses = () => api.get('/courses/')
export const getCourse = (id) => api.get(`/courses/${id}`)
export const createCourse = (data) => api.post('/courses/', data)
export const regenerateContent = (courseId, data) =>
  api.post(`/courses/${courseId}/generate`, data)

// Nodes
export const addNode = (courseId, data) =>
  api.post(`/courses/${courseId}/nodes`, data)
export const updateNode = (nodeId, data) =>
  api.put(`/courses/nodes/${nodeId}`, data)
export const deleteNode = (nodeId) =>
  api.delete(`/courses/nodes/${nodeId}`)
export const regenerateNode = (nodeId, instructions) =>
  api.post(`/courses/nodes/${nodeId}/generate`, null, {
    params: instructions ? { custom_instructions: instructions } : {},
  })

// Videos
export const startVideoGeneration = (courseId) =>
  api.post(`/videos/${courseId}/generate`)
export const getVideoTask = (taskId) => api.get(`/videos/tasks/${taskId}`)
export const getCourseVideoTasks = (courseId) =>
  api.get(`/videos/${courseId}/tasks`)

export default api
