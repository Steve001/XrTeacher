<template>
  <div class="panorama-page">
    <div class="nav-bar">
      <a-button type="text" class="back-btn" @click="handleBack">
        <template #icon><arrow-left-outlined /></template>
        {{ isPptEmbed ? 'Back to PPT' : 'Back' }}
      </a-button>
      <span class="title">360 Panorama - Four Great Inventions</span>
      <a-button v-if="isPptEmbed" type="primary" danger size="small" class="close-btn" @click="handleBack">
        Close & Return to PPT
      </a-button>
    </div>

    <PanoramaViewer
      ref="viewerRef"
      :key="currentSceneId"
      :image-src="currentImage"
      :initial-lon="currentScene.initialLon"
      :initial-lat="currentScene.initialLat"
      :initial-fov="90"
      :auto-rotate="autoRotate"
      :hotspots="currentHotspots"
      :guides="currentGuides"
      @navigate="onNavigate"
    />

    <div class="controls-hint">
      <span class="scene-indicator">{{ currentScene.name }}</span>
      <span>拖拽旋转 &middot; 滚轮缩放 &middot; 点击箭头导航</span>
      <a-switch v-model:checked="autoRotate" size="small" class="rotate-toggle" />
      <span class="toggle-label">自动旋转</span>
    </div>

  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeftOutlined } from '@ant-design/icons-vue'
import PanoramaViewer from '../components/PanoramaViewer.vue'

const route = useRoute()
const router = useRouter()
const viewerRef = ref(null)
const autoRotate = ref(false)
const currentSceneId = ref('exterior')

const isPptEmbed = computed(() => route.query.embed === 'ppt')

// 顺时针 = lon 增大，逆时针 = lon 减小
// 博物馆外: 顺时针 120° → initialLon=120
// 博物馆内: 逆时针 120° → initialLon=-120
// 四大发明展厅: 顺时针 120° → initialLon=120
const scenes = {
  exterior: {
    name: '博物馆外',
    image: '/static/museum.png',
    initialLon: 170,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'enter-museum',
        lon: 170,
        lat: 0,
        targetLon: 170,
        targetLat: 0,
        label: '进入博物馆',
        targetScene: 'interior'
      }
    ]
  },
  interior: {
    name: '博物馆大厅',
    image: '/static/intern.png',
    initialLon: -150,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'go-zaozhi',
        lon: -150,
        lat: 0,
        targetLon: -150,
        targetLat: 0,
        label: '火药展厅',
        targetScene: 'huoyao'
      },
      {
        id: 'go-yinshua',
        lon: -30,
        lat: 0,
        targetLon: -30,
        targetLat: 0,
        label: '指南针展厅',
        targetScene: 'zhinan'
      },
      {
        id: 'go-huoyao',
        lon: 60,
        lat: 0,
        targetLon: 60,
        targetLat: 0,
        label: '造纸术展厅',
        targetScene: 'zaozhi'
      },
      {
        id: 'go-zhinan',
        lon: 150,
        lat: 0,
        targetLon: 150,
        targetLat: 0,
        label: '印刷术展厅',
        targetScene: 'yinshua'
      }
    ]
  },
  zaozhi: {
    name: '造纸术展厅',
    image: '/static/zaozhi.png',
    initialLon: 120,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'back-from-zaozhi',
        lon: 120,
        lat: 0,
        targetLon: -150,
        targetLat: 0,
        label: '返回大厅',
        targetScene: 'interior'
      }
    ]
  },
  yinshua: {
    name: '印刷术展厅',
    image: '/static/yinshua.png',
    initialLon: 120,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'back-from-yinshua',
        lon: 120,
        lat: 0,
        targetLon: -30,
        targetLat: 0,
        label: '返回大厅',
        targetScene: 'interior'
      }
    ]
  },
  huoyao: {
    name: '火药展厅',
    image: '/static/huoyao.png',
    initialLon: 120,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'back-from-huoyao',
        lon: 120,
        lat: 0,
        targetLon: 60,
        targetLat: 0,
        label: '返回大厅',
        targetScene: 'interior'
      }
    ]
  },
  zhinan: {
    name: '指南针展厅',
    image: '/static/zhinan.png',
    initialLon: 120,
    initialLat: 0,
    hotspots: [],
    guides: [
      {
        id: 'back-from-zhinan',
        lon: 120,
        lat: 0,
        targetLon: 150,
        targetLat: 0,
        label: '返回大厅',
        targetScene: 'interior'
      }
    ]
  }
}

const currentScene = computed(() => scenes[currentSceneId.value])
const currentImage = computed(() => currentScene.value.image)
const currentHotspots = computed(() => currentScene.value.hotspots)
const currentGuides = computed(() => currentScene.value.guides)

function onNavigate(guide) {
  if (scenes[guide.targetScene]) {
    currentSceneId.value = guide.targetScene
  }
}

function handleBack() {
  if (isPptEmbed.value) {
    if (window.history.length > 1) {
      window.history.back()
    } else {
      window.location.replace('about:blank')
    }
  } else {
    router.back()
  }
}


</script>

<style scoped>
.panorama-page {
  position: fixed;
  inset: 0;
  background: #000;
  z-index: 1000;
}

.nav-bar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: linear-gradient(to bottom, rgba(0,0,0,0.6), transparent);
}

.back-btn {
  color: #fff !important;
}

.close-btn {
  margin-left: auto;
}

.title {
  color: #fff;
  font-size: 16px;
  font-weight: 500;
}

.controls-hint {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: linear-gradient(to top, rgba(0,0,0,0.6), transparent);
  color: rgba(255,255,255,0.7);
  font-size: 13px;
}

.rotate-toggle {
  margin-left: auto;
}

.scene-indicator {
  background: rgba(82, 196, 26, 0.8);
  padding: 2px 10px;
  border-radius: 10px;
  font-weight: 500;
  color: #fff;
  margin-right: 8px;
}

.toggle-label {
  color: rgba(255,255,255,0.7);
  font-size: 13px;
}
</style>
