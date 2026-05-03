<template>
  <div class="video-player">
    <video
      ref="videoRef"
      class="w-full rounded-lg bg-black"
      controls
      :src="src"
      preload="metadata"
    >
      您的浏览器不支持视频播放
    </video>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  src: { type: String, required: true },
})

const videoRef = ref(null)
</script>

<style scoped>
.video-player video {
  max-height: 500px;
  object-fit: contain;
}
</style>
