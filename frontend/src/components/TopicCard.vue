<template>
  <a-card hoverable class="topic-card" @click="$emit('select', topic)">
    <div class="h-32 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg mb-3 flex items-center justify-center">
      <book-outlined class="text-4xl text-white" />
    </div>
    <a-card-meta :title="topic.name">
      <template #description>
        <p class="text-gray-500 text-sm line-clamp-2">{{ topic.description }}</p>
      </template>
    </a-card-meta>
  </a-card>
</template>

<script setup>
import { BookOutlined } from '@ant-design/icons-vue'

defineProps({
  topic: { type: Object, required: true },
})
defineEmits(['select'])
</script>

<style scoped>
.topic-card {
  transition: transform 0.2s;
}
.topic-card:hover {
  transform: translateY(-4px);
}
</style>
