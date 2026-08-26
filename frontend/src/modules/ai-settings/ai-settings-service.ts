import type { FetchClient } from '../../shared/services/module-service'

export interface AISettingsData {
  provider: 'openai_compatible'
  baseUrl: string | null
  model: string | null
  timeoutSeconds: number
  apiKeyConfigured: boolean
  source: 'environment' | 'local' | 'unconfigured'
  writable: boolean
}

export interface AISettingsUpdate {
  provider: 'openai_compatible'
  baseUrl: string
  model: string
  apiKey?: string
  timeoutSeconds: number
}

export interface ConnectionTestResult {
  ok: boolean
  message: string
  latencyMs: number
}

export interface AISettingsService {
  loadSettings(): Promise<AISettingsData>
  saveSettings(update: AISettingsUpdate): Promise<AISettingsData>
  testConnection(): Promise<ConnectionTestResult>
}

type SettingsPayload = {
  provider: 'openai_compatible'
  base_url: string | null
  model: string | null
  timeout_seconds: number
  api_key_configured: boolean
  source: 'environment' | 'local' | 'unconfigured'
  writable: boolean
}

function mapSettings(payload: SettingsPayload): AISettingsData {
  return {
    provider: payload.provider,
    baseUrl: payload.base_url,
    model: payload.model,
    timeoutSeconds: payload.timeout_seconds,
    apiKeyConfigured: payload.api_key_configured,
    source: payload.source,
    writable: payload.writable,
  }
}

async function requireJson<T>(response: Response, action: string): Promise<T> {
  if (!response.ok) {
    throw new Error(`${action}失败：${response.status}`)
  }
  return response.json() as Promise<T>
}

export function createAISettingsService(
  apiBaseUrl = '/api/v1',
  fetcher: FetchClient = fetch,
): AISettingsService {
  const baseUrl = apiBaseUrl.replace(/\/$/, '')
  const endpoint = `${baseUrl}/settings/ai`
  return {
    async loadSettings() {
      const payload = await requireJson<SettingsPayload>(
        await fetcher(endpoint, { headers: { Accept: 'application/json' } }),
        '配置加载',
      )
      return mapSettings(payload)
    },
    async saveSettings(update) {
      const payload = await requireJson<SettingsPayload>(
        await fetcher(endpoint, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            provider: update.provider,
            base_url: update.baseUrl,
            model: update.model,
            ...(update.apiKey ? { api_key: update.apiKey } : {}),
            timeout_seconds: update.timeoutSeconds,
          }),
        }),
        '配置保存',
      )
      return mapSettings(payload)
    },
    async testConnection() {
      const payload = await requireJson<{ ok: boolean; message: string; latency_ms: number }>(
        await fetcher(`${endpoint}/test`, { method: 'POST' }),
        '连接测试',
      )
      return { ok: payload.ok, message: payload.message, latencyMs: payload.latency_ms }
    },
  }
}

export const aiSettingsService = createAISettingsService(
  import.meta.env.VITE_API_BASE_URL ?? '/api/v1',
)
