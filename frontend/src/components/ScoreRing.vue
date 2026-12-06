<script setup>
import { computed } from 'vue'

const props = defineProps({
  score: { type: Number, required: true },
})

const R = 60
const CIRC = 2 * Math.PI * R
const offset = computed(() => CIRC * (1 - props.score / 100))
const color = computed(() => {
  if (props.score >= 85) return '#22a06b'
  if (props.score >= 70) return '#2b5cff'
  if (props.score >= 50) return '#f5a623'
  return '#e5484d'
})
</script>

<template>
  <svg viewBox="0 0 140 140" class="ring">
    <circle cx="70" cy="70" :r="R" fill="none" stroke="#edf0f7" stroke-width="12" />
    <circle
      cx="70" cy="70" :r="R" fill="none" :stroke="color" stroke-width="12"
      stroke-linecap="round" :stroke-dasharray="CIRC" :stroke-dashoffset="offset"
      transform="rotate(-90 70 70)" style="transition: stroke-dashoffset 0.8s cubic-bezier(0.2, 0.8, 0.2, 1);"
    />
    <text x="70" y="72" text-anchor="middle" :fill="color" font-size="38" font-weight="800" font-family="Consolas, monospace">{{ score }}</text>
    <text x="70" y="97" text-anchor="middle" fill="#64748b" font-size="12">综合得分</text>
  </svg>
</template>
