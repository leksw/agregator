<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { fetchSchedule, type MasterSchedule, type ScheduleDay } from '@/api/client'
import { toLocalISODate as toISO } from '@/utils/date'
import AppSpinner from '@/components/AppSpinner.vue'

function mondayOf(d: Date): Date {
  const copy = new Date(d)
  const mondayOffset = (copy.getDay() + 6) % 7
  copy.setDate(copy.getDate() - mondayOffset)
  copy.setHours(0, 0, 0, 0)
  return copy
}

const weekStart = ref(mondayOf(new Date()))
const schedules = ref<MasterSchedule[]>([])
const loading = ref(false)
const error = ref('')

// Bookings can change between visits, so a cached week is only reused for a short while —
// long enough to make flipping back and forth between weeks feel instant, not so long that
// a stale booking list lingers.
const CACHE_TTL_MS = 60_000
const cache = new Map<string, { data: MasterSchedule[]; cachedAt: number }>()

const weekEnd = computed(() => {
  const d = new Date(weekStart.value)
  d.setDate(d.getDate() + 6)
  return d
})

const weekDates = computed(() => {
  const dates: Date[] = []
  for (let i = 0; i < 7; i++) {
    const d = new Date(weekStart.value)
    d.setDate(d.getDate() + i)
    dates.push(d)
  }
  return dates
})

const weekLabel = computed(() => {
  const fmt = (d: Date) => d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit' })
  return `${fmt(weekStart.value)} – ${fmt(weekEnd.value)}`
})

const rows = computed(() => {
  const isoDates = weekDates.value.map(toISO)
  return schedules.value.map((m) => ({
    master: m.master,
    cells: isoDates.map((iso): ScheduleDay | undefined => m.days.find((d) => d.date === iso)),
  }))
})

function dayLabel(d: Date): string {
  return d.toLocaleDateString('ru-RU', { weekday: 'short', day: '2-digit', month: '2-digit' })
}

const today = new Date()
today.setHours(0, 0, 0, 0)

function isPast(d: Date): boolean {
  return d.getTime() < today.getTime()
}

function isToday(d: Date): boolean {
  return d.getTime() === today.getTime()
}

function formatTime(hms: string): string {
  return hms.slice(0, 5)
}

function formatBookingTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
}

async function load() {
  const dateFrom = toISO(weekStart.value)
  const dateTo = toISO(weekEnd.value)
  const key = `${dateFrom}_${dateTo}`

  const cached = cache.get(key)
  if (cached && Date.now() - cached.cachedAt < CACHE_TTL_MS) {
    schedules.value = cached.data
    error.value = ''
    return
  }

  loading.value = true
  error.value = ''
  try {
    const data = await fetchSchedule(dateFrom, dateTo)
    schedules.value = data
    cache.set(key, { data, cachedAt: Date.now() })
  } catch {
    error.value = 'Не удалось загрузить расписание'
  } finally {
    loading.value = false
  }
}

function shiftWeek(days: number) {
  const d = new Date(weekStart.value)
  d.setDate(d.getDate() + days)
  weekStart.value = d
  load()
}

onMounted(load)
</script>

<template>
  <main class="page">
    <h1>Расписание мастеров</h1>

    <div class="toolbar">
      <button type="button" class="btn btn--ghost btn--small" @click="shiftWeek(-7)">← Пред. неделя</button>
      <span class="week-label">{{ weekLabel }}</span>
      <button type="button" class="btn btn--ghost btn--small" @click="shiftWeek(7)">След. неделя →</button>
    </div>

    <p v-if="loading" class="loading-row"><AppSpinner /> Загрузка...</p>
    <p v-else-if="error" class="banner banner--error">{{ error }}</p>
    <p v-else-if="rows.length === 0" class="hint">Нет активных мастеров.</p>

    <div v-else class="grid-wrapper">
      <table class="grid">
        <thead>
          <tr>
            <th class="grid__master-col">Мастер</th>
            <th
              v-for="d in weekDates"
              :key="d.toISOString()"
              :class="{ 'is-past': isPast(d), 'is-today': isToday(d) }"
            >
              {{ dayLabel(d) }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.master.id">
            <td class="grid__master-col">{{ row.master.name }}</td>
            <td
              v-for="(cell, i) in row.cells"
              :key="i"
              :class="{ 'is-past': isPast(weekDates[i]!), 'is-today': isToday(weekDates[i]!) }"
            >
              <template v-if="cell && cell.working.length">
                <div v-for="w in cell.working" :key="w.start" class="working">
                  {{ formatTime(w.start) }}–{{ formatTime(w.end) }}
                </div>
                <div v-for="b in cell.bookings" :key="b.start" class="booking" :title="b.service_name">
                  {{ formatBookingTime(b.start) }}–{{ formatBookingTime(b.end) }} · {{ b.service_name }}
                </div>
              </template>
              <span v-else class="day-off">выходной</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </main>
</template>

<style scoped>
.page {
  max-width: 960px;
  margin: 0 auto;
  padding: 2.5rem 1rem 4rem;
}

h1 {
  color: var(--color-heading);
  font-size: 1.6rem;
  margin-bottom: 1.5rem;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.week-label {
  font-weight: 600;
}

.btn {
  border: none;
  border-radius: 8px;
  padding: 0.4rem 0.9rem;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
}

.btn--ghost {
  background: transparent;
  color: var(--color-accent);
  border: 1px solid var(--color-accent);
}

.btn--ghost:hover {
  background: var(--color-accent);
  color: var(--color-accent-contrast);
}

.banner {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
}

.banner--error {
  background: color-mix(in srgb, var(--color-danger) 12%, transparent);
  color: var(--color-danger);
}

.hint {
  opacity: 0.6;
}

.loading-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  opacity: 0.8;
}

.grid-wrapper {
  overflow-x: auto;
}

.grid {
  border-collapse: collapse;
  width: 100%;
  font-size: 0.85rem;
}

.grid th,
.grid td {
  border: 1px solid var(--color-border);
  padding: 0.5rem 0.6rem;
  vertical-align: top;
  text-align: left;
  min-width: 110px;
}

.grid th {
  background: var(--color-background-soft);
  font-weight: 600;
  white-space: nowrap;
}

.grid__master-col {
  min-width: 120px;
  font-weight: 600;
  white-space: nowrap;
}

.working {
  color: var(--color-text);
  opacity: 0.6;
  font-size: 0.78rem;
  margin-bottom: 0.3rem;
}

.booking {
  background: var(--color-background-soft);
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 0.2rem 0.4rem;
  margin-bottom: 0.25rem;
  font-size: 0.78rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.day-off {
  opacity: 0.4;
  font-size: 0.8rem;
}

.grid td.is-past,
.grid th.is-past {
  background: var(--color-background-soft);
  opacity: 0.55;
}

.grid th.is-today {
  color: var(--color-accent);
}

.grid td.is-today {
  box-shadow: inset 0 0 0 1px var(--color-accent);
}
</style>
