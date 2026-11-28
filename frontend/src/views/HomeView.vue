<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import {
  fetchMasters,
  fetchServices,
  recommend,
  type MasterListItem,
  type RecommendResponse,
  type ServiceListItem,
} from '@/api/client'
import { toLocalISODate } from '@/utils/date'
import AppSpinner from '@/components/AppSpinner.vue'

const masters = ref<MasterListItem[]>([])
const services = ref<ServiceListItem[]>([])
const catalogLoading = ref(false)
const catalogError = ref('')

const selectedServiceId = ref<number | null>(null)
const selectedMasterIds = ref<number[]>([])
const dates = ref<string[]>([])

const submitting = ref(false)
const submitError = ref('')
const result = ref<RecommendResponse | null>(null)
const hasSearched = ref(false)

const reasonText: Record<string, string> = {
  no_matching_masters: 'Нет мастеров, подходящих под указанные критерии.',
  no_availability: 'Свободных слотов не нашлось в ближайшее время.',
}

const resultReasonText = computed(() => {
  if (!result.value?.reason) return ''
  return reasonText[result.value.reason] ?? result.value.reason
})

async function loadCatalog() {
  catalogLoading.value = true
  catalogError.value = ''
  try {
    const [masterList, serviceList] = await Promise.all([fetchMasters(), fetchServices()])
    masters.value = masterList
    services.value = serviceList
  } catch {
    catalogError.value = 'Не удалось загрузить список мастеров/услуг'
  } finally {
    catalogLoading.value = false
  }
}

function toggleMaster(id: number) {
  const idx = selectedMasterIds.value.indexOf(id)
  if (idx === -1) {
    selectedMasterIds.value.push(id)
  } else {
    selectedMasterIds.value.splice(idx, 1)
  }
}

const todayISO = toLocalISODate(new Date())

function addDate() {
  dates.value.push('')
}

function removeDate(index: number) {
  dates.value.splice(index, 1)
}

function formatSlot(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleString('ru-RU', {
    weekday: 'short',
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

async function submit() {
  submitting.value = true
  submitError.value = ''
  result.value = null
  try {
    const validDates = dates.value.filter((d) => d && d >= todayISO)
    result.value = await recommend({
      service_id: selectedServiceId.value,
      master_ids: selectedMasterIds.value.length ? selectedMasterIds.value : null,
      dates: validDates.length ? validDates : null,
    })
  } catch {
    submitError.value = 'Не удалось получить рекомендацию'
  } finally {
    submitting.value = false
    hasSearched.value = true
  }
}

onMounted(loadCatalog)
</script>

<template>
  <main class="page">
    <h1>Подбор мастера</h1>
    <p class="lead">
      Подберём наименее загруженного мастера, начиная с самых квалифицированных, и предложим
      свободные слоты для записи.
    </p>
    <p v-if="catalogLoading" class="loading-row"><AppSpinner /> Загрузка...</p>
    <p v-else-if="catalogError" class="banner banner--error">{{ catalogError }}</p>

    <form v-else class="form" @submit.prevent="submit">
      <label class="field">
        <span class="field__label">Услуга</span>
        <select v-model="selectedServiceId">
          <option :value="null">Любая услуга</option>
          <option v-for="service in services" :key="service.id" :value="service.id">
            {{ service.name }} ({{ service.duration_minutes }} мин)
          </option>
        </select>
      </label>

      <fieldset class="field">
        <legend>Мастера <span class="optional">(необязательно)</span></legend>
        <div class="checkbox-list">
          <label v-for="master in masters" :key="master.id" class="checkbox">
            <input
              type="checkbox"
              :checked="selectedMasterIds.includes(master.id)"
              @change="toggleMaster(master.id)"
            />
            <span>{{ master.name }}</span>
          </label>
        </div>
      </fieldset>

      <fieldset class="field">
        <legend>Удобные даты <span class="optional">(необязательно)</span></legend>
        <div v-for="(_, index) in dates" :key="index" class="date-row">
          <input v-model="dates[index]" type="date" :min="todayISO" />
          <button type="button" class="icon-btn" title="Убрать дату" @click="removeDate(index)">✕</button>
        </div>
        <button type="button" class="btn btn--ghost btn--small" @click="addDate">+ добавить дату</button>
      </fieldset>

      <button type="submit" class="btn btn--primary" :disabled="submitting">
        <AppSpinner v-if="submitting" :size="14" />
        {{ submitting ? 'Подбираем…' : 'Подобрать мастера' }}
      </button>
    </form>

    <p v-if="submitError" class="banner banner--error">{{ submitError }}</p>

    <section v-if="result" class="result">
      <template v-if="result.master && result.service">
        <div class="result__header">
          <h2>{{ result.master.name }}</h2>
        </div>
        <p class="result__service">
          {{ result.service.name }} · {{ result.service.duration_minutes }} мин ·
          {{ result.service.price.toLocaleString('ru-RU') }} ₸
        </p>
        <div class="slots">
          <span v-for="slot in result.slots" :key="slot" class="slot">{{ formatSlot(slot) }}</span>
        </div>
      </template>
      <p v-else class="banner banner--empty">{{ resultReasonText }}</p>
    </section>
    <p v-else-if="!hasSearched" class="hint">
      Заполните форму и нажмите «Подобрать мастера» — поля не обязательны, можно оставить пустыми.
    </p>
  </main>
</template>

<style scoped>
.page {
  max-width: 640px;
  margin: 0 auto;
  padding: 2.5rem 1rem 4rem;
}

h1 {
  color: var(--color-heading);
  font-size: 1.6rem;
  margin-bottom: 0.4rem;
}

.lead {
  color: var(--color-text);
  opacity: 0.8;
  margin-bottom: 1.75rem;
  max-width: 48ch;
}

.form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.field {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.5rem;
  border: none;
  padding: 0;
}

.field__label {
  font-weight: 600;
  font-size: 0.9rem;
}

fieldset.field {
  border: 1px solid var(--color-border);
  border-radius: 10px;
  padding: 1rem 1.1rem 1.1rem;
  width: 100%;
}

legend {
  font-weight: 600;
  font-size: 0.9rem;
  padding: 0 0.3rem;
}

.optional {
  font-weight: 400;
  opacity: 0.6;
  font-size: 0.85em;
}

select,
input[type='date'] {
  width: 100%;
  padding: 0.55rem 0.7rem;
  border: 1px solid var(--color-border);
  border-radius: 8px;
  background: var(--color-background);
  color: var(--color-text);
}

select:focus,
input[type='date']:focus {
  outline: 2px solid var(--color-accent);
  outline-offset: 1px;
}

.checkbox-list {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  width: 100%;
}

.checkbox {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  font-weight: normal;
  cursor: pointer;
}

.checkbox input {
  width: 1.05rem;
  height: 1.05rem;
  accent-color: var(--color-accent);
}

.muted {
  opacity: 0.6;
  font-size: 0.9em;
}

.date-row {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
  width: 100%;
}

.date-row input {
  flex: 1;
}

.icon-btn {
  border: 1px solid var(--color-border);
  background: var(--color-background);
  border-radius: 8px;
  width: 2.25rem;
  cursor: pointer;
}

.icon-btn:hover {
  border-color: var(--color-danger);
  color: var(--color-danger);
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  border: none;
  border-radius: 8px;
  padding: 0.65rem 1.4rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.15s;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn--primary {
  background: var(--color-accent);
  color: var(--color-accent-contrast);
  align-self: flex-start;
}

.btn--primary:hover:not(:disabled) {
  background: var(--color-accent-hover);
}

.btn--ghost {
  background: transparent;
  color: var(--color-accent);
  border: 1px solid var(--color-accent);
  align-self: flex-start;
}

.btn--ghost:hover {
  background: var(--color-accent);
  color: var(--color-accent-contrast);
}

.btn--small {
  padding: 0.4rem 0.9rem;
  font-size: 0.85rem;
}

.banner {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
}

.banner--error {
  background: color-mix(in srgb, var(--color-danger) 12%, transparent);
  color: var(--color-danger);
}

.banner--empty {
  background: var(--color-background-soft);
  color: var(--color-text);
  opacity: 0.8;
}

.hint {
  margin-top: 1.5rem;
  font-size: 0.85rem;
  opacity: 0.6;
}

.loading-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  opacity: 0.8;
}

.result {
  margin-top: 2.5rem;
  padding: 1.25rem 1.4rem;
  border: 1px solid var(--color-border);
  border-radius: 12px;
  background: var(--color-background-soft);
}

.result__header {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-bottom: 0.3rem;
}

.result__header h2 {
  font-size: 1.2rem;
  color: var(--color-heading);
}

.result__service {
  opacity: 0.8;
  margin-bottom: 1rem;
}

.slots {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.slot {
  padding: 0.45rem 0.8rem;
  border-radius: 999px;
  background: var(--color-background);
  border: 1px solid var(--color-border);
  font-size: 0.85rem;
  white-space: nowrap;
}
</style>
