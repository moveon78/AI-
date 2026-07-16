<template>
  <div class="metric-strip">
    <article v-for="item in items" :key="item.label" class="metric-item">
      <span>{{ item.label }}</span>
      <strong>
        {{ item.value }}
        <small v-if="item.unit">{{ item.unit }}</small>
      </strong>
    </article>
  </div>
</template>

<script setup>
defineProps({
  items: {
    type: Array,
    default: () => []
  }
})
</script>
