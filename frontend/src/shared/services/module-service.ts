export interface ModuleOverview {
  module: 'topic-decision' | 'material-library'
  status: 'ready'
}

export interface ModuleService<T> {
  load(): Promise<T>
}

export type FetchClient = (
  input: RequestInfo | URL,
  init?: RequestInit,
) => Promise<Response>

export async function loadModuleOverview(
  apiBaseUrl: string,
  modulePath: 'topics' | 'materials',
  expectedModule: ModuleOverview['module'],
  fetcher: FetchClient = fetch,
): Promise<ModuleOverview> {
  const baseUrl = apiBaseUrl.replace(/\/$/, '')
  const response = await fetcher(`${baseUrl}/${modulePath}/overview`, {
    headers: { Accept: 'application/json' },
  })

  if (!response.ok) {
    throw new Error(`模块状态请求失败：${response.status}`)
  }

  const payload: unknown = await response.json()
  if (typeof payload !== 'object' || payload === null) {
    throw new Error('模块状态响应无效')
  }

  const record = payload as Record<string, unknown>
  if (record.module !== expectedModule || record.status !== 'ready') {
    throw new Error('模块状态响应无效')
  }

  return { module: expectedModule, status: 'ready' }
}
