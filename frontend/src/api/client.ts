import axios from 'axios'

export const apiClient = axios.create({
  baseURL: '/api',
})

export interface MasterListItem {
  id: number
  name: string
}

export interface ServiceListItem {
  id: number
  name: string
  duration_minutes: number
}

export interface RecommendRequest {
  service_id?: number | null
  master_ids?: number[] | null
  dates?: string[] | null
}

export interface RecommendMaster {
  id: number
  name: string
}

export interface RecommendService {
  id: number
  name: string
  duration_minutes: number
  price: number
}

export interface RecommendResponse {
  master: RecommendMaster | null
  service: RecommendService | null
  slots: string[]
  reason: string | null
}

export interface WorkingWindow {
  start: string
  end: string
}

export interface ScheduleBooking {
  start: string
  end: string
  service_name: string
}

export interface ScheduleDay {
  date: string
  working: WorkingWindow[]
  bookings: ScheduleBooking[]
}

export interface MasterSchedule {
  master: RecommendMaster
  days: ScheduleDay[]
}

export async function fetchMasters(): Promise<MasterListItem[]> {
  const { data } = await apiClient.get<MasterListItem[]>('/masters')
  return data
}

export async function fetchSchedule(dateFrom: string, dateTo: string): Promise<MasterSchedule[]> {
  const { data } = await apiClient.get<MasterSchedule[]>('/schedule', {
    params: { date_from: dateFrom, date_to: dateTo },
  })
  return data
}

export async function fetchServices(): Promise<ServiceListItem[]> {
  const { data } = await apiClient.get<ServiceListItem[]>('/services')
  return data
}

export async function recommend(payload: RecommendRequest): Promise<RecommendResponse> {
  const { data } = await apiClient.post<RecommendResponse>('/recommendations', payload)
  return data
}
