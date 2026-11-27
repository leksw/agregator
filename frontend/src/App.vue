<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <header>
    <div class="bar">
      <span class="brand">Agregator</span>
      <nav>
        <RouterLink to="/">Подбор мастера</RouterLink>
        <RouterLink to="/schedule">Расписание</RouterLink>
        <RouterLink to="/about">О сервисе</RouterLink>
      </nav>
    </div>
  </header>

  <RouterView />
</template>

<style scoped>
header {
  border-bottom: 1px solid var(--color-border);
  background: var(--color-background-soft);
}

.bar {
  max-width: 960px;
  margin: 0 auto;
  padding: 1rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.brand {
  font-weight: 700;
  font-size: 1.1rem;
  color: var(--color-heading);
}

nav {
  display: flex;
  gap: 1.5rem;
}

nav a {
  color: var(--color-text);
  font-size: 0.95rem;
  padding-bottom: 2px;
  border-bottom: 2px solid transparent;
}

nav a:hover {
  text-decoration: none;
  color: var(--color-heading);
}

nav a.router-link-exact-active {
  color: var(--color-heading);
  font-weight: 600;
  border-bottom-color: var(--color-accent);
}
</style>
