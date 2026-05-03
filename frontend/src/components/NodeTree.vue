<template>
  <div class="node-tree">
    <a-tree
      :tree-data="treeData"
      :default-expand-all="true"
      :selected-keys="selectedKeys"
      @select="onSelect"
      show-line
    >
      <template #title="{ title, key, dataRef }">
        <div class="flex items-center justify-between w-full pr-2 group">
          <span class="truncate">{{ title }}</span>
          <a-button
            type="text"
            size="small"
            danger
            class="opacity-0 group-hover:opacity-100 transition-opacity"
            @click.stop="$emit('delete', dataRef)"
          >
            <delete-outlined />
          </a-button>
        </div>
      </template>
    </a-tree>

    <div v-if="!treeData.length" class="text-center text-gray-400 py-6">
      暂无节点，点击上方按钮添加
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { DeleteOutlined } from '@ant-design/icons-vue'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  selectedNode: { type: Object, default: null },
})
const emit = defineEmits(['select', 'delete'])

const selectedKeys = computed(() =>
  props.selectedNode ? [props.selectedNode.id] : []
)

const treeData = computed(() => {
  const rootNodes = props.nodes.filter((n) => !n.parent_id)
  return rootNodes.map((n) => buildTree(n))
})

function buildTree(node) {
  const children = props.nodes.filter((n) => n.parent_id === node.id)
  return {
    key: node.id,
    title: node.title,
    dataRef: node,
    children: children.length ? children.map((c) => buildTree(c)) : undefined,
  }
}

function onSelect(keys, info) {
  if (keys.length && info.node?.dataRef) {
    emit('select', info.node.dataRef)
  }
}
</script>
