<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { createItem, fetchItems, type Item } from '@/api/client'

const items = ref<Item[]>([])
const newTitle = ref('')
const loading = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = await fetchItems()
  } catch (e) {
    error.value = 'Не удалось загрузить данные с API'
  } finally {
    loading.value = false
  }
}

async function add() {
  if (!newTitle.value.trim()) return
  await createItem(newTitle.value.trim())
  newTitle.value = ''
  await load()
}

onMounted(load)
</script>

<template>
  <main class="home">
    <h1>Agregator</h1>

    <form @submit.prevent="add">
      <input v-model="newTitle" placeholder="Новый item" />
      <button type="submit">Добавить</button>
    </form>

    <p v-if="loading">Загрузка...</p>
    <p v-else-if="error">{{ error }}</p>
    <ul v-else>
      <li v-for="item in items" :key="item.id">{{ item.title }}</li>
    </ul>
  </main>
</template>

<style scoped>
.home {
  max-width: 640px;
  margin: 0 auto;
  padding: 2rem 1rem;
}
form {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 1rem;
}
</style>
