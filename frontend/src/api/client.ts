import axios from 'axios'

export const apiClient = axios.create({
  baseURL: '/api',
})

export interface Item {
  id: number
  title: string
  created_at: string
}

export async function fetchItems(): Promise<Item[]> {
  const { data } = await apiClient.get<Item[]>('/items')
  return data
}

export async function createItem(title: string): Promise<Item> {
  const { data } = await apiClient.post<Item>('/items', { title })
  return data
}
