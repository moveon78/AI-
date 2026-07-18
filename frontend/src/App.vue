<template>
  <AppLayout v-if="route.meta.requiresAuth && !route.meta.bare">
    <router-view v-slot="{ Component, route: currentRoute }">
      <transition name="page-shell" mode="out-in">
        <component :is="Component" :key="currentRoute.path" />
      </transition>
    </router-view>
  </AppLayout>
  <router-view v-else v-slot="{ Component, route: currentRoute }">
    <transition name="page-shell" mode="out-in">
      <component :is="Component" :key="currentRoute.path" />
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
    opacity 280ms var(--ease-premium, cubic-bezier(0.22, 1, 0.36, 1)),
    transform 320ms var(--ease-premium, cubic-bezier(0.22, 1, 0.36, 1)),
    filter 280ms var(--ease-premium, cubic-bezier(0.22, 1, 0.36, 1));
}

.page-shell-enter-from {
  opacity: 0;
  transform: translateY(10px);
  filter: blur(2px);
}

.page-shell-leave-to {
  opacity: 0;
  transform: translateY(-6px);
  filter: blur(1px);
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
