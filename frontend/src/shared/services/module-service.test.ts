import { describe, expect, it } from 'vitest'

import { loadModuleOverview } from './module-service'

describe('loadModuleOverview', () => {
  it('loads and validates a module overview from the configured API', async () => {
    const requestedUrls: string[] = []
    const fetcher = async (input: RequestInfo | URL) => {
      requestedUrls.push(String(input))
      return new Response(JSON.stringify({ module: 'topic-decision', status: 'ready' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    }

    const overview = await loadModuleOverview(
      'http://localhost:8000/api/v1/',
      'topics',
      'topic-decision',
      fetcher,
    )

    expect(overview).toEqual({ module: 'topic-decision', status: 'ready' })
    expect(requestedUrls).toEqual(['http://localhost:8000/api/v1/topics/overview'])
  })

  it('rejects an invalid module response', async () => {
    const fetcher = async () => new Response(JSON.stringify({ module: 'wrong', status: 'ready' }))

    await expect(
      loadModuleOverview('/api/v1', 'materials', 'material-library', fetcher),
    ).rejects.toThrow('模块状态响应无效')
  })
})
