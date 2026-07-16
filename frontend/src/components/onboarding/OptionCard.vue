<template>
  <button
    type="button"
    class="option-card"
    :class="[toneClass, { selected }]"
    :aria-pressed="selected"
    @click="$emit('select')"
  >
    <span class="selection-badge" aria-hidden="true">
      <svg viewBox="0 0 20 20" role="presentation">
        <path d="M5.5 10.2 8.6 13.4 14.6 7.2" />
      </svg>
    </span>

    <div class="option-art">
      <OnboardingIllustration :kind="illustration" />
    </div>

    <div class="option-copy">
      <strong>{{ label }}</strong>
      <p>{{ description }}</p>
    </div>
  </button>
</template>

<script setup>
import { computed } from 'vue'
import OnboardingIllustration from './OnboardingIllustration.vue'

const props = defineProps({
  label: {
    type: String,
    required: true
  },
  description: {
    type: String,
    required: true
  },
  illustration: {
    type: String,
    default: 'score'
  },
  tone: {
    type: String,
    default: 'sage'
  },
  selected: {
    type: Boolean,
    default: false
  }
})

defineEmits(['select'])

const toneClass = computed(() => `tone-${props.tone}`)
</script>

<style scoped>
.option-card {
  position: relative;
  display: grid;
  align-content: start;
  gap: 18px;
  min-height: 214px;
  padding: 24px 20px 22px;
  text-align: left;
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid rgba(16, 36, 64, 0.08);
  border-radius: 24px;
  box-shadow: 0 12px 30px rgba(16, 36, 64, 0.08);
  transition:
    transform 180ms cubic-bezier(0.2, 0.8, 0.2, 1),
    box-shadow 220ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 180ms cubic-bezier(0.2, 0.8, 0.2, 1),
    background 220ms cubic-bezier(0.22, 1, 0.36, 1);
}

.option-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 18px 45px rgba(16, 36, 64, 0.12);
}

.option-card:focus-visible {
  outline: none;
  box-shadow:
    0 0 0 4px rgba(94, 127, 113, 0.16),
    0 18px 45px rgba(16, 36, 64, 0.12);
}

.option-card.selected {
  background: linear-gradient(180deg, rgba(251, 252, 250, 0.98), rgba(234, 242, 236, 0.96));
  border-width: 2px;
}

.selection-badge {
  position: absolute;
  top: 16px;
  right: 16px;
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  color: white;
  background: #52776b;
  border-radius: 999px;
  opacity: 0;
  transform: scale(0.84);
  transition: opacity 180ms ease, transform 180ms ease;
}

.option-card.selected .selection-badge {
  opacity: 1;
  transform: scale(1);
}

.selection-badge svg {
  width: 14px;
  height: 14px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.6;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.option-art {
  display: grid;
  width: 98px;
  height: 98px;
  place-items: center;
  border-radius: 28px;
}

.tone-sage {
  color: #52776b;
}

.tone-sage .option-art {
  background: linear-gradient(180deg, rgba(234, 242, 236, 0.98), rgba(220, 234, 225, 0.94));
}

.tone-mist {
  color: #5d8691;
}

.tone-mist .option-art {
  background: linear-gradient(180deg, rgba(233, 240, 245, 0.98), rgba(219, 232, 239, 0.94));
}

.tone-gold {
  color: #9a7b43;
}

.tone-gold .option-art {
  background: linear-gradient(180deg, rgba(249, 243, 229, 0.98), rgba(242, 231, 204, 0.96));
}

.tone-soft {
  color: #7d789a;
}

.tone-soft .option-art {
  background: linear-gradient(180deg, rgba(241, 239, 248, 0.98), rgba(231, 226, 242, 0.95));
}

.tone-sage.selected,
.tone-sage:hover {
  border-color: #52776b;
}

.tone-mist.selected,
.tone-mist:hover {
  border-color: #5d8691;
}

.tone-gold.selected,
.tone-gold:hover {
  border-color: #9a7b43;
}

.tone-soft.selected,
.tone-soft:hover {
  border-color: #7d789a;
}

.option-copy {
  display: grid;
  gap: 8px;
}

.option-copy strong {
  font-size: 1.08rem;
  line-height: 1.35;
  color: #10243f;
}

.option-copy p {
  margin: 0;
  color: #526173;
  line-height: 1.68;
  font-size: 0.94rem;
}
</style>
