<template>
  <AppLayout v-if="route.meta.requiresAuth || route.meta.appLayout">
    <router-view v-slot="{ Component, route: currentRoute }">
      <transition name="page-shell" mode="out-in">
        <component :is="Component" :key="currentRoute.fullPath" />
      </transition>
    </router-view>
  </AppLayout>
  <router-view v-else v-slot="{ Component, route: currentRoute }">
    <transition name="page-shell" mode="out-in">
      <component :is="Component" :key="currentRoute.fullPath" />
    </transition>
  </router-view>
</template>

<script setup>
import { useRoute } from 'vue-router'
import AppLayout from './layouts/AppLayout.vue'

const route = useRoute()
</script>

<style scoped>
.page-shell-enter-active,
.page-shell-leave-active {
  transition:
    opacity 220ms var(--ease-standard),
    transform 220ms var(--ease-standard),
    filter 220ms var(--ease-standard);
  will-change: opacity, transform, filter;
}

.page-shell-enter-from {
  opacity: 0;
  transform: translateY(14px);
  filter: saturate(0.96);
}

.page-shell-leave-to {
  opacity: 0;
  transform: translateY(-8px);
  filter: saturate(0.98);
}

@media (prefers-reduced-motion: reduce) {
  .page-shell-enter-active,
  .page-shell-leave-active {
    transition: none;
  }

  .page-shell-enter-from,
  .page-shell-leave-to {
    opacity: 1;
    transform: none;
    filter: none;
  }
}
</style>
