<template>
  <div class="max-w-7xl mx-auto">
    <a-page-header
      :title="course?.title || '课程编辑'"
      :sub-title="course ? `${course.topic?.name} · ${course.scene?.name}` : ''"
      @back="$router.push('/')"
    >
      <template #extra>
        <a-button @click="regenerateAll" :loading="regenerating">
          重新生成内容
        </a-button>
        <a-button type="primary" @click="$router.push(`/course/${courseId}/preview`)">
          生成视频
        </a-button>
      </template>
    </a-page-header>

    <div v-if="loading" class="flex justify-center py-12">
      <a-spin size="large" />
    </div>

    <div v-else class="flex gap-6">
      <!-- Left: Node Tree -->
      <div class="w-80 flex-shrink-0">
        <a-card title="课程节点">
          <template #extra>
            <a-button type="link" size="small" @click="showAddNode = true">
              <plus-outlined /> 添加节点
            </a-button>
          </template>
          <NodeTree
            :nodes="nodes"
            :selected-node="selectedNode"
            @select="selectNode"
            @delete="handleDeleteNode"
          />
        </a-card>
      </div>

      <!-- Right: Node Content Preview -->
      <div class="flex-1">
        <a-card v-if="selectedNode">
          <template #title>
            <div class="flex items-center gap-2">
              <span>{{ selectedNode.title }}</span>
              <a-button type="link" size="small" @click="editNode">
                编辑
              </a-button>
            </div>
          </template>

          <div class="space-y-4">
            <div>
              <h4 class="text-sm font-medium text-gray-600 mb-2">讲解内容</h4>
              <div class="bg-gray-50 p-4 rounded-lg text-gray-700 leading-relaxed">
                {{ selectedNode.content || '暂无内容' }}
              </div>
            </div>

            <div>
              <h4 class="text-sm font-medium text-gray-600 mb-2">视频画面描述</h4>
              <div class="bg-blue-50 p-4 rounded-lg text-gray-600 text-sm italic">
                {{ selectedNode.video_prompt || '暂无视频描述' }}
              </div>
            </div>

            <div class="flex gap-2 pt-2">
              <a-button size="small" @click="regenerateSingleNode" :loading="nodeRegenerating">
                AI 重新生成
              </a-button>
            </div>
          </div>
        </a-card>

        <a-card v-else class="text-center py-12 text-gray-400">
          <p>请从左侧选择一个节点查看详情</p>
        </a-card>
      </div>
    </div>

    <!-- Add Node Modal -->
    <a-modal v-model:open="showAddNode" title="添加自定义节点" @ok="handleAddNode">
      <a-form layout="vertical">
        <a-form-item label="节点标题" required>
          <a-input v-model:value="newNode.title" placeholder="例如：造纸术 - 详细技法" />
        </a-form-item>
        <a-form-item label="讲解内容">
          <a-textarea v-model:value="newNode.content" placeholder="输入讲解内容，留空则由 AI 自动生成" :rows="4" />
        </a-form-item>
        <a-form-item label="父节点">
          <a-select v-model:value="newNode.parent_id" allow-clear placeholder="选择父节点（可选）">
            <a-select-option v-for="n in rootNodes" :key="n.id" :value="n.id">
              {{ n.title }}
            </a-select-option>
          </a-select>
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { PlusOutlined } from '@ant-design/icons-vue'
import { message } from 'ant-design-vue'
import { getCourse, addNode, deleteNode, regenerateContent, regenerateNode } from '../api'
import NodeTree from '../components/NodeTree.vue'

const route = useRoute()
const router = useRouter()
const courseId = parseInt(route.params.courseId)

const loading = ref(true)
const regenerating = ref(false)
const nodeRegenerating = ref(false)
const course = ref(null)
const nodes = ref([])
const selectedNode = ref(null)
const showAddNode = ref(false)
const newNode = ref({ title: '', content: '', parent_id: null })

const rootNodes = computed(() => nodes.value.filter((n) => !n.parent_id))

onMounted(async () => {
  try {
    const { data } = await getCourse(courseId)
    course.value = data
    nodes.value = flattenNodes(data.nodes || [])
  } finally {
    loading.value = false
  }
})

function flattenNodes(nodeList, result = []) {
  for (const node of nodeList) {
    result.push(node)
    if (node.children?.length) {
      flattenNodes(node.children, result)
    }
  }
  return result
}

function selectNode(node) {
  selectedNode.value = node
}

function editNode() {
  router.push(`/course/${courseId}/node/${selectedNode.value.id}`)
}

async function handleAddNode() {
  if (!newNode.value.title.trim()) {
    message.warning('请输入节点标题')
    return
  }
  const { data } = await addNode(courseId, {
    ...newNode.value,
    order_index: nodes.value.length,
  })
  nodes.value.push(data)
  showAddNode.value = false
  newNode.value = { title: '', content: '', parent_id: null }
  message.success('节点添加成功')
}

async function handleDeleteNode(node) {
  await deleteNode(node.id)
  nodes.value = nodes.value.filter((n) => n.id !== node.id)
  if (selectedNode.value?.id === node.id) {
    selectedNode.value = null
  }
  message.success('节点已删除')
}

async function regenerateAll() {
  regenerating.value = true
  try {
    const { data } = await regenerateContent(courseId, {})
    course.value = data
    nodes.value = flattenNodes(data.nodes || [])
    selectedNode.value = null
    message.success('内容已重新生成')
  } finally {
    regenerating.value = false
  }
}

async function regenerateSingleNode() {
  if (!selectedNode.value) return
  nodeRegenerating.value = true
  try {
    const { data } = await regenerateNode(selectedNode.value.id)
    const idx = nodes.value.findIndex((n) => n.id === data.id)
    if (idx !== -1) nodes.value[idx] = data
    selectedNode.value = data
    message.success('节点内容已重新生成')
  } finally {
    nodeRegenerating.value = false
  }
}
</script>
