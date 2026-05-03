<template>
  <div class="max-w-4xl mx-auto">
    <a-page-header
      :title="`编辑: ${node?.title || ''}`"
      @back="$router.push(`/course/${courseId}`)"
    />

    <div v-if="loading" class="flex justify-center py-12">
      <a-spin size="large" />
    </div>

    <a-card v-else>
      <a-form layout="vertical" class="space-y-4">
        <a-form-item label="节点标题">
          <a-input v-model:value="form.title" />
        </a-form-item>

        <a-form-item label="讲解内容">
          <a-textarea v-model:value="form.content" :rows="8" placeholder="输入讲解内容..." />
        </a-form-item>

        <a-form-item label="视频画面描述 (英文 Prompt)">
          <a-textarea
            v-model:value="form.video_prompt"
            :rows="4"
            placeholder="English prompt for video generation..."
          />
        </a-form-item>

        <div class="flex gap-3">
          <a-button type="primary" @click="saveNode" :loading="saving">
            保存修改
          </a-button>
          <a-button @click="regenerateWithAI" :loading="regenerating">
            AI 重新生成
          </a-button>
          <a-button @click="showRegenerateModal = true">
            AI 自定义生成
          </a-button>
        </div>
      </a-form>
    </a-card>

    <!-- Custom Regenerate Modal -->
    <a-modal
      v-model:open="showRegenerateModal"
      title="AI 自定义生成"
      @ok="regenerateWithCustom"
      :confirm-loading="regenerating"
    >
      <a-form-item label="给 AI 的额外指令">
        <a-textarea
          v-model:value="customInstructions"
          :rows="4"
          placeholder="例如：重点讲解造纸术中的蒸煮工序，语言更加生动有趣"
        />
      </a-form-item>
    </a-modal>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import { getCourse, updateNode, regenerateNode } from '../api'

const route = useRoute()
const router = useRouter()
const courseId = parseInt(route.params.courseId)
const nodeId = parseInt(route.params.nodeId)

const loading = ref(true)
const saving = ref(false)
const regenerating = ref(false)
const showRegenerateModal = ref(false)
const customInstructions = ref('')
const node = ref(null)
const form = ref({
  title: '',
  content: '',
  video_prompt: '',
})

onMounted(async () => {
  try {
    const { data } = await getCourse(courseId)
    const allNodes = flattenNodes(data.nodes || [])
    node.value = allNodes.find((n) => n.id === nodeId)
    if (node.value) {
      form.value = {
        title: node.value.title,
        content: node.value.content || '',
        video_prompt: node.value.video_prompt || '',
      }
    }
  } finally {
    loading.value = false
  }
})

function flattenNodes(nodeList, result = []) {
  for (const n of nodeList) {
    result.push(n)
    if (n.children?.length) flattenNodes(n.children, result)
  }
  return result
}

async function saveNode() {
  saving.value = true
  try {
    await updateNode(nodeId, form.value)
    message.success('保存成功')
    router.push(`/course/${courseId}`)
  } finally {
    saving.value = false
  }
}

async function regenerateWithAI() {
  regenerating.value = true
  try {
    const { data } = await regenerateNode(nodeId)
    form.value.content = data.content || ''
    form.value.video_prompt = data.video_prompt || ''
    message.success('AI 已重新生成内容')
  } finally {
    regenerating.value = false
  }
}

async function regenerateWithCustom() {
  regenerating.value = true
  try {
    const { data } = await regenerateNode(nodeId, customInstructions.value)
    form.value.content = data.content || ''
    form.value.video_prompt = data.video_prompt || ''
    showRegenerateModal.value = false
    customInstructions.value = ''
    message.success('AI 已根据您的指令重新生成内容')
  } finally {
    regenerating.value = false
  }
}
</script>
