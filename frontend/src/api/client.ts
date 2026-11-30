import type {
  AlertResponse,
  DeviceCreate,
  DeviceResponse,
  DeviceStatus,
  HealthResponse,
} from './types'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) headers.set('Content-Type', 'application/json')

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    credentials: 'include',
    headers,
  })

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`
    try {
      const payload = (await response.json()) as { detail?: unknown }
      if (typeof payload.detail === 'string') message = payload.detail
      else if (payload.detail) message = JSON.stringify(payload.detail)
    } catch {
      // Keep the HTTP status message when the response is not JSON.
    }
    throw new Error(message)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

export function apiGet<T>(path: string): Promise<T> {
  return apiRequest<T>(path)
}

export function apiPost<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, { method: 'POST', body: JSON.stringify(body) })
}

export function apiPatch<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, { method: 'PATCH', body: JSON.stringify(body) })
}

export function apiPut<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, { method: 'PUT', body: JSON.stringify(body) })
}

export function apiDelete(path: string): Promise<void> {
  return apiRequest<void>(path, { method: 'DELETE' })
}

export function getHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>('/health')
}

export function listDevices(): Promise<DeviceResponse[]> {
  return apiGet<DeviceResponse[]>('/devices')
}

export function getAlerts(): Promise<AlertResponse[]> {
  return apiGet<AlertResponse[]>('/alerts')
}

export function createDevice(device: DeviceCreate): Promise<DeviceResponse> {
  return apiPost<DeviceResponse>('/devices', device)
}

export function updateDeviceStatus(deviceId: string, status: DeviceStatus): Promise<DeviceResponse> {
  return apiPatch<DeviceResponse>(`/devices/${encodeURIComponent(deviceId)}/status`, { status })
}

export type DeviceUpdate = Omit<DeviceCreate, 'device_id'>

export function updateDevice(deviceId: string, device: DeviceUpdate): Promise<DeviceResponse> {
  return apiPut<DeviceResponse>(`/devices/${encodeURIComponent(deviceId)}`, device)
}

export function deleteDevice(deviceId: string): Promise<void> {
  return apiDelete(`/devices/${encodeURIComponent(deviceId)}`)
}