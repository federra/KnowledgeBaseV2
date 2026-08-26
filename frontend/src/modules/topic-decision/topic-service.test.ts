import { describe, expect, it, vi } from 'vitest'

import { createTopicService } from './topic-service'

const payload = {
  status: 'ready',
  ranking_boards: [{
    board_type: 'redfruit_hot_play',
    label: '红果热播榜',
    items: [{
      record_id: 'rf-001', rank: 1, title: '演示作品', summary: '摘要',
      metric_display: '热度 100', source_url: 'https://example.com/1',
      collected_at: '2026-08-26T08:00:00+08:00', is_demo: true,
    }],
  }],
  signal_summaries: [{
    key: '人群|共情|边界', audience: '人群', primary_emotion: '共情', mother_theme: '边界',
    raw_social_points: 10, raw_content_points: 8, social_heat: 100, content_heat: 80,
    sample_count: 2, evidence_record_ids: ['rf-001'],
  }],
  candidates: [{
    id: 'topic-001', title: '候选', audience: '人群', primary_emotion: '共情', secondary_emotion: null,
    mother_theme: '边界', narrative_mechanism: '公开反击', protagonist_identity: '主角',
    current_conflict: '冲突', counter_action: '反击', long_track: '长线', social_heat: 100,
    content_heat: 80, story_completeness: 100, evidence_coverage: 75, saturation_score: 34,
    saturation_level: 'low', priority_score: 89, future_window: '未来4～8周',
    future_window_reasoning: '增长信号更强。',
    metric_explanations: [{ metric: 'saturation_score', value: 34, formula: '公式', reasoning: '理由', evidence_record_ids: ['rf-001'] }],
    positive_evidence: [{ record_id: 'rf-001', source_platform: 'redfruit', board_type: 'redfruit_hot_play', rank: 1, title: '演示作品', summary: '摘要', source_url: 'https://example.com/1', collected_at: '2026-08-26T08:00:00+08:00' }],
    negative_evidence: [], counter_evidence_status: 'not_found', similar_works: ['rf-001'],
  }],
  selected_id: 'topic-001', calculation_version: 'topic-mvp-v1', source_hash: 'sha256:test',
  generated_at: '2026-08-26T08:30:00+08:00', stale: false, is_demo: true,
} as const

describe('topic service', () => {
  it('loads and maps the workspace contract to frontend names', async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify(payload), { status: 200 }))
    const result = await createTopicService('http://localhost:8000/api/v1/', fetcher).load()

    expect(fetcher).toHaveBeenCalledWith(
      'http://localhost:8000/api/v1/topics/workspace',
      expect.objectContaining({ headers: { Accept: 'application/json' } }),
    )
    expect(result.rankingBoards[0]?.items[0]?.metricDisplay).toBe('热度 100')
    expect(result.candidates[0]?.futureWindowReasoning).toBe('增长信号更强。')
  })

  it('posts the rebuild request', async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify(payload), { status: 200 }))
    await createTopicService('/api/v1', fetcher).rebuild()

    expect(fetcher).toHaveBeenCalledWith(
      '/api/v1/topics/rebuild',
      expect.objectContaining({ method: 'POST' }),
    )
  })

  it('surfaces the backend error message', async () => {
    const fetcher = vi.fn(async () => new Response(JSON.stringify({
      detail: { code: 'ai_not_configured', message: '请先配置 AI 模型' },
    }), { status: 409 }))

    await expect(createTopicService('/api/v1', fetcher).rebuild()).rejects.toThrow('请先配置 AI 模型')
  })
})
