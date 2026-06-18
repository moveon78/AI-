<template>
  <div class="step-progress">
    <button
      type="button"
      class="back-button"
      :disabled="disableBack"
      aria-label="返回上一步"
      @click="$emit('back')"
    >
      <svg viewBox="0 0 20 20" role="presentation" aria-hidden="true">
        <path d="m11.8 4.8-5.2 5.2 5.2 5.2" />
      </svg>
    </button>

    <div class="progress-copy">
      <span>步骤 {{ currentLabel }} / {{ total }}</span>
      <div class="progress-track" aria-hidden="true">
        <span
          v-for="index in total"
          :key="index"
          class="progress-dot"
          :class="{ active: index <= currentLabel }"
        ></span>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  currentLabel: {
    type: Number,
    required: true
  },
  total: {
    type: Number,
    required: true
  },
  disableBack: {
    type: Boolean,
    default: false
  }
})

defineEmits(['back'])
</script>

<style scoped>
.step-progress {
  display: flex;
  align-items: center;
  gap: 16px;
  width: min(860px, 100%);
  margin: 0 auto;
}

.back-button {
  display: grid;
  width: 48px;
  height: 48px;
  flex: 0 0 auto;
  place-items: center;
  color: #10243f;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(16, 36, 64, 0.1);
  border-radius: 999px;
  box-shadow: 0 10px 24px rgba(16, 36, 64, 0.06);
  transition:
    transform 180ms cubic-bezier(0.2, 0.8, 0.2, 1),
    box-shadow 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 180ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

.back-button:hover:not(:disabled) {
  transform: translateY(-2px);
  border-color: rgba(82, 119, 107, 0.36);
  box-shadow: 0 14px 28px rgba(16, 36, 64, 0.1);
}

.back-button:focus-visible {
  outline: none;
  box-shadow:
    0 0 0 4px rgba(94, 127, 113, 0.15),
    0 14px 28px rgba(16, 36, 64, 0.1);
}

.back-button:disabled {
  opacity: 0.46;
  cursor: default;
  transform: none;
}

.back-button svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.1;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.progress-copy {
  display: grid;
  gap: 10px;
  min-width: 0;
  flex: 1;
}

.progress-copy span {
  color: #526173;
  font-size: 0.84rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.progress-track {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.progress-dot {
  height: 8px;
  border-radius: 999px;
  background: rgba(16, 36, 64, 0.08);
  transition:
    transform 180ms ease,
    background 180ms ease;
}

.progress-dot.active {
  background: linear-gradient(90deg, #7ca38f, #52776b);
  transform: scaleY(1.08);
}
</style>
