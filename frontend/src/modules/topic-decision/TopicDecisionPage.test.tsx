import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { ModuleService } from '../../shared/services/module-service'
import { TopicDecisionPage } from './TopicDecisionPage'
import type { TopicWorkspaceData } from './topic-service'

const workspace: TopicWorkspaceData = {
  candidates: [
    {
      id: 'topic-test',
      title: '测试选题',
      audience: '测试观众',
      coreEmotion: '期待',
      saturation: '低',
      signal: '测试信号',
    },
  ],
  selectedId: 'topic-test',
}

function serviceReturning(data: TopicWorkspaceData): ModuleService<TopicWorkspaceData> {
  return { load: async () => data }
}

describe('TopicDecisionPage states', () => {
  it('shows loading while the service is pending', () => {
    const service = { load: () => new Promise<TopicWorkspaceData>(() => undefined) }
    render(<TopicDecisionPage service={service} />)
    expect(screen.getByRole('status')).toHaveTextContent('正在加载')
  })

  it('renders loaded topic candidates', async () => {
    render(<TopicDecisionPage service={serviceReturning(workspace)} />)
    expect(await screen.findByRole('heading', { level: 3, name: '测试选题' })).toBeInTheDocument()
  })

  it('shows empty when no candidates are returned', async () => {
    render(<TopicDecisionPage service={serviceReturning({ candidates: [], selectedId: null })} />)
    expect(await screen.findByText('暂无数据')).toBeInTheDocument()
  })

  it('shows the service failure', async () => {
    const service = { load: async () => Promise.reject(new Error('选题加载失败')) }
    render(<TopicDecisionPage service={service} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('选题加载失败')
  })
})
