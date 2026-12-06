<script setup>
import { computed, nextTick, ref, watch } from 'vue'

const props = defineProps({
  code: { type: String, required: true },
  activeStart: { type: Number, default: 0 },
  activeEnd: { type: Number, default: 0 },
})

const lines = computed(() => props.code.split('\n'))
const panel = ref(null)

watch(
  () => props.activeStart,
  async (line) => {
    if (!line) return
    await nextTick()
    const el = panel.value?.querySelector(`[data-line="${line}"]`)
    el?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  }
)
</script>

<template>
  <div ref="panel" class="codepanel">
    <div
      v-for="(line, i) in lines"
      :key="i"
      class="code-line"
      :class="{ active: i + 1 >= activeStart && i + 1 <= activeEnd }"
      :data-line="i + 1"
    >
      <span class="ln">{{ i + 1 }}</span>
      <span class="lc">{{ line || ' ' }}</span>
    </div>
  </div>
</template>
