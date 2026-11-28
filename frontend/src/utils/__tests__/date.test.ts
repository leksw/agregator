import { afterEach, describe, expect, it } from 'vitest'
import { toLocalISODate } from '../date'

describe('toLocalISODate', () => {
  const originalTZ = process.env.TZ

  afterEach(() => {
    process.env.TZ = originalTZ
  })

  it('keeps the local calendar date east of UTC, unlike toISOString', () => {
    process.env.TZ = 'Europe/Moscow' // UTC+3
    const localMidnight = new Date(2026, 10, 29, 0, 0, 0) // Nov 29, 2026, 00:00 local

    expect(toLocalISODate(localMidnight)).toBe('2026-11-29')
    // toISOString() converts to UTC first, so this local midnight becomes the previous
    // day there — the exact bug this function replaces (ScheduleView showed Saturday's
    // schedule under the Sunday column for users in UTC+ timezones).
    expect(localMidnight.toISOString().slice(0, 10)).toBe('2026-11-28')
  })

  it('keeps the local calendar date west of UTC', () => {
    process.env.TZ = 'America/Los_Angeles' // UTC-8
    const localMidnight = new Date(2026, 10, 29, 0, 0, 0)

    expect(toLocalISODate(localMidnight)).toBe('2026-11-29')
  })

  it('pads single-digit month and day', () => {
    process.env.TZ = 'UTC'
    const d = new Date(2026, 0, 5, 0, 0, 0)

    expect(toLocalISODate(d)).toBe('2026-01-05')
  })
})
