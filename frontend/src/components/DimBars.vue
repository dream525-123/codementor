<script setup>
import { computed } from 'vue'

const props = defineProps({
  dimensions: { type: Array, required: true },
})

function colorFor(score) {
  if (score >= 85) return '#22a06b'
  if (score >= 70) return '#2b5cff'
  if (score >= 50) return '#f5a623'
  return '#e5484d'
}

const rows = computed(() =>
  props.dimensions.map((d) => ({ ...d, color: colorFor(d.score) }))
)
</script>

<template>
  <div>
    <div v-for="d in rows" :key="d.key" class="dim-row" :title="d.comment">
      <span class="dim-name">{{ d.name }}</span>
      <div class="dim-bar">
        <div class="dim-fill" :style="{ width: d.score + '%', background: d.color }" />
      </div>
      <span class="dim-score" :style="{ color: d.color }">{{ d.score }}</span>
    </div>
  </div>
</template>
