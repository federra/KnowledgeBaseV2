import { fireEvent, render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { TopicDecisionPage } from './TopicDecisionPage'
import type { TopicService, TopicWorkspaceData } from './topic-service'

function makeWorkspace(candidateCount = 2): TopicWorkspaceData {
  const candidateTemplates = [
    {
      id: 'topic-boundary-001',
      title: '消失的家庭群管理员',
      audience: '25—40岁女性',
      primaryEmotion: '共情',
      secondaryEmotion: '爽感',
      motherTheme: '守护自己',
      narrativeMechanism: '公开反击',
      protagonistIdentity: '社区网格员',
      currentConflict: '拒绝替家人偿债后遭到公开指责',
      counterAction: '公开家庭账目并退出无底线兜底',
      longTrack: '建立社区互助服务并重建个人生活',
      socialHeat: 100,
      contentHeat: 80,
      storyCompleteness: 100,
      evidenceCoverage: 100,
      saturationScore: 34,
      saturationLevel: 'low' as const,
      priorityScore: 89,
      futureWindow: '未来4～8周',
      futureWindowReasoning: '基于榜单结构推理：增长信号高于成熟信号。',
      metricExplanations: [
        {
          metric: 'saturation_score',
          value: 34,
          formula: '100 × (0.50 × 榜单覆盖率 + 0.50 × 排名压力)',
          reasoning: '榜单覆盖率0.20，排名压力0.48。',
          evidenceRecordIds: ['rf-hot-001'],
        },
      ],
      positiveEvidence: [
        {
          recordId: 'dy-social-001',
          sourcePlatform: 'douyin' as const,
          boardType: 'douyin_social',
          rank: 1,
          title: '演示热点：守住家庭边界',
          summary: '用户开始讨论家庭边界。',
          sourceUrl: 'https://example.com/douyin/social/1',
          collectedAt: '2026-08-26T08:00:00+08:00',
        },
      ],
      negativeEvidence: [],
      counterEvidenceStatus: 'not_found' as const,
      similarWorks: ['rf-hot-001'],
    },
    {
      id: 'topic-county-001',
      title: '县城重新出发',
      audience: '25—40岁职场人',
      primaryEmotion: '爽感',
      secondaryEmotion: null,
      motherTheme: '重建生活',
      narrativeMechanism: '身份反差',
      protagonistIdentity: '返乡程序员',
      currentConflict: '失业后面对家庭质疑',
      counterAction: '用技术解决真实生产问题',
      longTrack: '建立县域数字服务团队',
      socialHeat: 80,
      contentHeat: 60,
      storyCompleteness: 100,
      evidenceCoverage: 75,
      saturationScore: 55,
      saturationLevel: 'medium' as const,
      priorityScore: 76,
      futureWindow: '未来2～4周',
      futureWindowReasoning: '基于榜单结构推理：增长与成熟信号接近。',
      metricExplanations: [],
      positiveEvidence: [],
      negativeEvidence: [],
      counterEvidenceStatus: 'insufficient' as const,
      similarWorks: [],
    },
  ]
  const candidates = Array.from({ length: candidateCount }, (_, index) => {
    const template = candidateTemplates[index % candidateTemplates.length]
    return {
      ...template,
      id: index < 2 ? template.id : `topic-generated-${index + 1}`,
      title: index < 2 ? template.title : `候选选题${index + 1}`,
    }
  })

  return {
    status: candidateCount > 0 ? 'ready' : 'empty',
    calculationVersion: 'topic-mvp-v1',
    sourceHash: 'sha256:test-source',
    generatedAt: '2026-08-26T08:30:00+08:00',
    stale: false,
    isDemo: true,
    selectedId: candidates[0]?.id ?? null,
    rankingBoards: [
      {
        boardType: 'redfruit_hot_play',
        label: '红果热播榜',
        items: Array.from({ length: 10 }, (_, index) => ({
          recordId: `rf-hot-${index + 1}`,
          rank: index + 1,
          title: `演示作品${index + 1}`,
          summary: `演示摘要${index + 1}`,
          metricDisplay: `演示指数 ${100 - index}`,
          sourceUrl: `https://example.com/redfruit/hot/${index + 1}`,
          collectedAt: '2026-08-26T08:00:00+08:00',
          isDemo: true,
        })),
      },
    ],
    signalSummaries: [
      {
        key: '25—40岁女性|共情|守护自己',
        audience: '25—40岁女性',
        primaryEmotion: '共情',
        motherTheme: '守护自己',
        rawSocialPoints: 10,
        rawContentPoints: 8,
        socialHeat: 100,
        contentHeat: 80,
        sampleCount: 2,
        evidenceRecordIds: ['dy-social-001', 'rf-hot-001'],
      },
    ],
    candidates,
  }
}

function serviceReturning(data: TopicWorkspaceData): TopicService {
  return { load: async () => data, rebuild: async () => data }
}

describe('TopicDecisionPage', () => {
  it('shows loading while the service is pending', () => {
    const service: TopicService = {
      load: () => new Promise<TopicWorkspaceData>(() => undefined),
      rebuild: async () => makeWorkspace(),
    }
    render(<TopicDecisionPage service={service} />)
    expect(screen.getByRole('status')).toHaveTextContent('正在加载')
  })

  it('renders a complete TOP10 board with source links', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace())} />)

    expect(await screen.findAllByTestId('ranking-row')).toHaveLength(10)
    expect(screen.getAllByRole('link', { name: '查看来源' })[0]).toHaveAttribute('target', '_blank')
  })

  it('renders emotion, mother theme and explainable candidate metrics', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace())} />)

    const emotionSection = (await screen.findByRole('heading', { name: '情绪信号' })).closest('section')
    const themeSection = screen.getByRole('heading', { name: '时代母题' }).closest('section')
    expect(within(emotionSection as HTMLElement).getByText('共情')).toBeInTheDocument()
    expect(within(themeSection as HTMLElement).getByText('守护自己')).toBeInTheDocument()
    expect(within(emotionSection as HTMLElement).getByText('社会热度 100')).toBeInTheDocument()
    expect(within(themeSection as HTMLElement).getByText('内容热度 80')).toBeInTheDocument()
    expect(screen.getByText('100 × (0.50 × 榜单覆盖率 + 0.50 × 排名压力)')).toBeInTheDocument()
    expect(screen.getByText('基于榜单结构推理：增长信号高于成熟信号。')).toBeInTheDocument()
  })

  it('filters candidates by audience and resets all filters', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace())} />)
    await screen.findByRole('button', { name: /消失的家庭群管理员/ })

    fireEvent.change(screen.getByLabelText('人群筛选'), { target: { value: '25—40岁职场人' } })
    expect(screen.queryByRole('button', { name: /消失的家庭群管理员/ })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: /县城重新出发/ })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: '重置筛选' }))
    expect(screen.getByRole('button', { name: /消失的家庭群管理员/ })).toBeInTheDocument()
  })

  it('shows five topic cards per page and pages through the rest', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace(7))} />)

    expect(await screen.findAllByTestId('candidate-card')).toHaveLength(5)
    expect(screen.queryByRole('button', { name: /候选选题6/ })).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: '下一组候选' }))
    expect(screen.getAllByTestId('candidate-card')).toHaveLength(2)
    expect(screen.getByRole('button', { name: /候选选题6/ })).toBeInTheDocument()
  })

  it('updates the analysis after selecting a topic card', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace())} />)
    const analysis = await screen.findByTestId('candidate-analysis')

    expect(within(analysis).getByRole('heading', { name: '消失的家庭群管理员' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /县城重新出发/ }))
    expect(within(analysis).getByRole('heading', { name: '县城重新出发' })).toBeInTheDocument()
    expect(within(analysis).getByText('返乡程序员')).toBeInTheDocument()
  })

  it('keeps the previous workspace visible when rebuild fails', async () => {
    const service: TopicService = {
      load: async () => makeWorkspace(),
      rebuild: async () => Promise.reject(new Error('模型服务暂时不可用')),
    }
    render(<TopicDecisionPage service={service} />)
    await screen.findByRole('button', { name: /消失的家庭群管理员/ })

    fireEvent.click(screen.getByRole('button', { name: '重新分析' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('模型服务暂时不可用')
    expect(screen.getByRole('button', { name: /消失的家庭群管理员/ })).toBeInTheDocument()
  })

  it('shows raw boards and an empty candidate state before first rebuild', async () => {
    render(<TopicDecisionPage service={serviceReturning(makeWorkspace(0))} />)

    expect(await screen.findAllByTestId('ranking-row')).toHaveLength(10)
    expect(screen.getByText('尚未生成候选选题')).toBeInTheDocument()
  })

  it('shows initial service failures', async () => {
    const service: TopicService = {
      load: async () => Promise.reject(new Error('选题加载失败')),
      rebuild: async () => makeWorkspace(),
    }
    render(<TopicDecisionPage service={service} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('选题加载失败')
  })
})
