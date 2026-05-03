<template>
  <a-card
    hoverable
    class="scene-card"
    :class="{ 'ring-2 ring-blue-500': selected }"
    @click="$emit('select', scene)"
  >
    <div class="h-40 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-lg mb-3 flex items-center justify-center">
      <compass-outlined class="text-5xl text-white" />
    </div>
    <a-card-meta :title="scene.name">
      <template #description>
        <p class="text-gray-500 text-sm">{{ scene.description }}</p>
      </template>
    </a-card-meta>
    <div v-if="selected" class="absolute top-2 right-2">
      <check-circle-outlined class="text-blue-500 text-xl" />
    </div>
  </a-card>
</template>

<script setup>
import { CompassOutlined, CheckCircleOutlined } from '@ant-design/icons-vue'

defineProps({
  scene: { type: Object, required: true },
  selected: { type: Boolean, default: false },
})
defineEmits(['select'])
</script>

<style scoped>
.scene-card {
  position: relative;
  transition: transform 0.2s;
}
.scene-card:hover {
  transform: translateY(-4px);
}
</style>
