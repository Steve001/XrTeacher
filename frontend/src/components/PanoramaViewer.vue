<template>
  <div ref="container" class="panorama-container" @mousedown="onMouseDown" @mousemove="onMouseMove" @mouseup="onMouseUp"
    @mouseleave="onMouseUp" @wheel="onWheel" @touchstart="onTouchStart" @touchmove="onTouchMove"
    @touchend="onTouchEnd">
    <div v-if="loading" class="loading-overlay">
      <a-spin size="large" tip="Loading panorama..." />
    </div>
    <!-- Hotspot markers -->
    <div
      v-for="marker in hotspotMarkers"
      :key="'h-' + marker.id"
      v-show="marker.visible"
      class="hotspot-marker"
      :style="{ left: marker.x + 'px', top: marker.y + 'px' }"
      @click.stop="$emit('select', marker.data)"
    >
      <div class="hotspot-dot"></div>
      <div class="hotspot-pulse"></div>
      <span class="hotspot-label">{{ marker.data.title }}</span>
    </div>
    <!-- Guide markers (3D arrows) -->
    <div
      v-for="guide in guideMarkers"
      :key="'g-' + guide.id"
      v-show="guide.visible && !animating"
      class="guide-marker"
      :style="{ left: guide.x + 'px', top: guide.y + 'px' }"
      @pointerdown.stop="onGuideClick(guide.data)"
    >
      <div class="guide-arrow">
        <svg width="48" height="48" viewBox="0 0 48 48">
          <circle cx="24" cy="24" r="22" fill="rgba(82,196,26,0.9)" stroke="#fff" stroke-width="2.5"/>
          <path d="M24 10 L34 24 L27 24 L27 36 L21 36 L21 24 L14 24 Z" fill="#fff"/>
        </svg>
      </div>
      <span class="guide-label">{{ guide.data.label }}</span>
    </div>
    <!-- Transition overlay -->
    <div v-if="animating" class="transition-overlay" :class="{ active: fadingOut }"></div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import * as THREE from 'three'

const props = defineProps({
  imageSrc: { type: String, required: true },
  initialLon: { type: Number, default: 0 },
  initialLat: { type: Number, default: 0 },
  initialFov: { type: Number, default: 30 },
  autoRotate: { type: Boolean, default: false },
  autoRotateSpeed: { type: Number, default: 0.3 },
  hotspots: { type: Array, default: () => [] },
  guides: { type: Array, default: () => [] }
})

const emit = defineEmits(['select', 'navigate'])

const container = ref(null)
const loading = ref(true)
const hotspotMarkers = reactive([])
const guideMarkers = reactive([])
const animating = ref(false)
const fadingOut = ref(false)

let scene, camera, renderer, sphere
let animationId
let lon = 0, lat = 0
let phi = 0, theta = 0
let isUserInteracting = false
let onPointerDownLon = 0, onPointerDownLat = 0
let onPointerDownX = 0, onPointerDownY = 0
let touchStartX = 0, touchStartY = 0

// Navigation animation state
let navAnimFrame = null
let navStartLon = 0, navStartLat = 0
let navTargetLon = 0, navTargetLat = 0
let navStartTime = 0
const NAV_DURATION = 1500

function hotspotToVector3(hotspot, radius) {
  const hPhi = THREE.MathUtils.degToRad(90 - hotspot.lat)
  const hTheta = THREE.MathUtils.degToRad(hotspot.lon)
  return new THREE.Vector3(
    radius * Math.sin(hPhi) * Math.cos(hTheta),
    radius * Math.cos(hPhi),
    radius * Math.sin(hPhi) * Math.sin(hTheta)
  )
}

function projectPoint(pointLon, pointLat, radius) {
  if (!camera || !container.value) return { x: 0, y: 0, visible: false }
  const el = container.value
  const pos3d = hotspotToVector3({ lon: pointLon, lat: pointLat }, radius)
  const dirTo = pos3d.clone().normalize()
  const cameraDir = new THREE.Vector3()
  camera.getWorldDirection(cameraDir)
  const dot = cameraDir.dot(dirTo)
  const projected = pos3d.clone().project(camera)
  return {
    x: (projected.x * 0.5 + 0.5) * el.clientWidth,
    y: (-projected.y * 0.5 + 0.5) * el.clientHeight,
    visible: dot > 0 && projected.z < 1
  }
}

function updateMarkerPositions() {
  while (hotspotMarkers.length < props.hotspots.length) {
    hotspotMarkers.push({ id: '', x: 0, y: 0, visible: false, data: {} })
  }
  while (hotspotMarkers.length > props.hotspots.length) hotspotMarkers.pop()

  props.hotspots.forEach((h, i) => {
    const p = projectPoint(h.lon, h.lat, 450)
    hotspotMarkers[i] = { id: h.id, ...p, data: h }
  })

  while (guideMarkers.length < props.guides.length) {
    guideMarkers.push({ id: '', x: 0, y: 0, visible: false, data: {} })
  }
  while (guideMarkers.length > props.guides.length) guideMarkers.pop()

  props.guides.forEach((g, i) => {
    const p = projectPoint(g.lon, g.lat, 400)
    guideMarkers[i] = { id: g.id, ...p, data: g }
  })
}

// Smooth easing
function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2
}

// Guide click handler — entry point
function onGuideClick(guide) {
  console.log('[Panorama] Guide clicked:', guide.label, '→', guide.targetScene)
  if (animating.value) {
    console.log('[Panorama] Already animating, ignoring click')
    return
  }
  startNavigation(guide)
}

function startNavigation(guide) {
  console.log('[Panorama] Starting navigation, current lon:', lon, 'lat:', lat)
  animating.value = true
  isUserInteracting = true

  navStartLon = lon
  navStartLat = lat
  navTargetLon = guide.targetLon
  navTargetLat = guide.targetLat

  // Normalize to shortest rotation path
  let deltaLon = navTargetLon - navStartLon
  while (deltaLon > 180) deltaLon -= 360
  while (deltaLon < -180) deltaLon += 360
  navTargetLon = navStartLon + deltaLon

  console.log('[Panorama] Animating from', navStartLon, 'to', navTargetLon)
  navStartTime = performance.now()
  navAnimFrame = requestAnimationFrame(() => animateNavigation(guide))
}

function animateNavigation(guide) {
  const now = performance.now()
  const elapsed = now - navStartTime
  const progress = Math.min(elapsed / NAV_DURATION, 1)
  const eased = easeInOutCubic(progress)

  lon = navStartLon + (navTargetLon - navStartLon) * eased
  lat = navStartLat + (navTargetLat - navStartLat) * eased

  if (progress < 1) {
    navAnimFrame = requestAnimationFrame(() => animateNavigation(guide))
  } else {
    console.log('[Panorama] Animation complete, fading out...')
    fadingOut.value = true
    setTimeout(() => {
      console.log('[Panorama] Emitting navigate:', guide.targetScene)
      emit('navigate', guide)
      setTimeout(() => {
        animating.value = false
        fadingOut.value = false
        isUserInteracting = false
        lon = guide.targetLon
        lat = guide.targetLat
        console.log('[Panorama] Navigation complete, reset state')
      }, 300)
    }, 500)
  }
}

function init() {
  const el = container.value
  if (!el) return

  lon = props.initialLon
  lat = props.initialLat

  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(props.initialFov, el.clientWidth / el.clientHeight, 1, 1100)

  renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setPixelRatio(window.devicePixelRatio)
  renderer.setSize(el.clientWidth, el.clientHeight)
  el.appendChild(renderer.domElement)

  console.log('[Panorama] Init, initial lon:', lon, 'lat:', lat)

  const geometry = new THREE.SphereGeometry(500, 60, 40)
  geometry.scale(-1, 1, 1)

  const material = new THREE.MeshBasicMaterial({ color: 0xffffff })
  sphere = new THREE.Mesh(geometry, material)
  scene.add(sphere)

  window.addEventListener('resize', onResize)
  animate()
  loadTexture(props.imageSrc)
}

function loadTexture(src) {
  loading.value = true
  console.log('[Panorama] Loading texture:', src)
  new THREE.TextureLoader().load(
    src,
    (texture) => {
      console.log('[Panorama] Texture loaded:', texture.image?.width, 'x', texture.image?.height)
      texture.colorSpace = THREE.SRGBColorSpace
      sphere.material.map?.dispose()
      sphere.material.map = texture
      sphere.material.needsUpdate = true
      loading.value = false
    },
    undefined,
    (err) => {
      console.error('[Panorama] Texture load error:', err)
      loading.value = false
    }
  )
}

function animate() {
  animationId = requestAnimationFrame(animate)
  update()
}

function update() {
  if (props.autoRotate && !isUserInteracting && !animating.value) {
    lon += props.autoRotateSpeed
  }

  lat = Math.max(-85, Math.min(85, lat))
  phi = THREE.MathUtils.degToRad(90 - lat)
  theta = THREE.MathUtils.degToRad(lon)

  const x = 500 * Math.sin(phi) * Math.cos(theta)
  const y = 500 * Math.cos(phi)
  const z = 500 * Math.sin(phi) * Math.sin(theta)

  camera.lookAt(x, y, z)
  renderer.render(scene, camera)
  updateMarkerPositions()
}

function onResize() {
  const el = container.value
  if (!el || !camera || !renderer) return
  camera.aspect = el.clientWidth / el.clientHeight
  camera.updateProjectionMatrix()
  renderer.setSize(el.clientWidth, el.clientHeight)
}

// Mouse controls
function onMouseDown(e) {
  if (animating.value) return
  isUserInteracting = true
  onPointerDownX = e.clientX
  onPointerDownY = e.clientY
  onPointerDownLon = lon
  onPointerDownLat = lat
}

function onMouseMove(e) {
  if (!isUserInteracting) return
  lon = (onPointerDownX - e.clientX) * 0.1 + onPointerDownLon
  lat = (e.clientY - onPointerDownY) * 0.1 + onPointerDownLat
}

function onMouseUp() {
  if (!animating.value) {
    isUserInteracting = false
  }
}

function onWheel(e) {
  e.preventDefault()
  camera.fov += e.deltaY * 0.05
  camera.fov = THREE.MathUtils.clamp(camera.fov, 30, 90)
  camera.updateProjectionMatrix()
}

// Touch controls
function onTouchStart(e) {
  if (animating.value) return
  if (e.touches.length === 1) {
    isUserInteracting = true
    touchStartX = e.touches[0].pageX
    touchStartY = e.touches[0].pageY
    onPointerDownLon = lon
    onPointerDownLat = lat
  }
}

function onTouchMove(e) {
  if (!isUserInteracting || e.touches.length !== 1) return
  lon = (touchStartX - e.touches[0].pageX) * 0.15 + onPointerDownLon
  lat = (e.touches[0].pageY - touchStartY) * 0.15 + onPointerDownLat
}

function onTouchEnd() {
  if (!animating.value) {
    isUserInteracting = false
  }
}

function onDeviceOrientation(e) {
  if (isUserInteracting || animating.value) return
  if (e.alpha !== null && e.beta !== null) {
    lon = e.alpha - 180
    lat = e.beta - 90
  }
}

// Reset camera when scene changes
function resetCamera() {
  lon = props.initialLon
  lat = props.initialLat
  isUserInteracting = false
  animating.value = false
  fadingOut.value = false
  if (navAnimFrame) {
    cancelAnimationFrame(navAnimFrame)
    navAnimFrame = null
  }
  console.log('[Panorama] Camera reset to lon:', lon, 'lat:', lat)
}

defineExpose({ loadTexture, resetCamera })

onMounted(() => {
  init()
  if (window.DeviceOrientationEvent) {
    window.addEventListener('deviceorientation', onDeviceOrientation)
  }
})

onBeforeUnmount(() => {
  if (animationId) cancelAnimationFrame(animationId)
  if (navAnimFrame) cancelAnimationFrame(navAnimFrame)
  window.removeEventListener('resize', onResize)
  window.removeEventListener('deviceorientation', onDeviceOrientation)
  if (renderer) {
    renderer.dispose()
    const el = container.value
    if (el && renderer.domElement.parentNode === el) {
      el.removeChild(renderer.domElement)
    }
  }
  if (sphere) {
    sphere.geometry.dispose()
    sphere.material.map?.dispose()
    sphere.material.dispose()
  }
})

watch(() => props.imageSrc, () => {
  if (!sphere) return
  loadTexture(props.imageSrc)
})
</script>

<style scoped>
.panorama-container {
  width: 100%;
  height: 100%;
  cursor: grab;
  overflow: hidden;
  position: relative;
}

.panorama-container:active {
  cursor: grabbing;
}

.loading-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.6);
  z-index: 10;
}

.hotspot-marker {
  position: absolute;
  transform: translate(-50%, -50%);
  z-index: 5;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: auto;
}

.hotspot-dot {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.95);
  border: 2px solid #1677ff;
  box-shadow: 0 0 8px rgba(22, 119, 255, 0.6);
  position: relative;
  z-index: 2;
}

.hotspot-pulse {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 2px solid #1677ff;
  animation: pulse 2s ease-out infinite;
  z-index: 1;
}

.hotspot-label {
  margin-top: 6px;
  color: #fff;
  font-size: 13px;
  font-weight: 500;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.8);
  white-space: nowrap;
  pointer-events: none;
}

.hotspot-marker:hover .hotspot-dot {
  background: #1677ff;
  transform: scale(1.3);
  transition: all 0.2s;
}

.guide-marker {
  position: absolute;
  transform: translate(-50%, -50%);
  z-index: 5;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: auto;
  animation: float 2s ease-in-out infinite;
}

.guide-arrow {
  filter: drop-shadow(0 2px 8px rgba(0, 0, 0, 0.5));
  transition: transform 0.2s;
}

.guide-marker:hover .guide-arrow {
  transform: scale(1.3);
}

.guide-label {
  margin-top: 6px;
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.8);
  white-space: nowrap;
  pointer-events: none;
  background: rgba(82, 196, 26, 0.8);
  padding: 3px 12px;
  border-radius: 12px;
}

@keyframes pulse {
  0% { width: 16px; height: 16px; opacity: 1; }
  100% { width: 48px; height: 48px; opacity: 0; }
}

@keyframes float {
  0%, 100% { transform: translate(-50%, -50%); }
  50% { transform: translate(-50%, -58%); }
}

.transition-overlay {
  position: absolute;
  inset: 0;
  background: #000;
  opacity: 0;
  transition: opacity 0.5s ease;
  pointer-events: none;
  z-index: 20;
}

.transition-overlay.active {
  opacity: 1;
}
</style>
