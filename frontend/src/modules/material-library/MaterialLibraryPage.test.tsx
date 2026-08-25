import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { ModuleService } from '../../shared/services/module-service'
import { MaterialLibraryPage } from './MaterialLibraryPage'
import type { MaterialWorkspaceData } from './material-service'

const workspace: MaterialWorkspaceData = {
  records: [
    {
      id: 'material-test',
      title: '测试素材',
      sourceType: '视频',
      status: '已完成',
      createdAt: '2026-08-25 10:00',
      knowledgeCount: 3,
    },
  ],
}

function serviceReturning(data: MaterialWorkspaceData): ModuleService<MaterialWorkspaceData> {
  return { load: async () => data }
}

describe('MaterialLibraryPage states', () => {
  it('shows loading while the service is pending', () => {
    const service = { load: () => new Promise<MaterialWorkspaceData>(() => undefined) }
    render(<MaterialLibraryPage service={service} />)
    expect(screen.getByRole('status')).toHaveTextContent('正在加载')
  })

  it('renders loaded material records', async () => {
    render(<MaterialLibraryPage service={serviceReturning(workspace)} />)
    expect(await screen.findByText('测试素材')).toBeInTheDocument()
  })

  it('shows empty when no materials are returned', async () => {
    render(<MaterialLibraryPage service={serviceReturning({ records: [] })} />)
    expect(await screen.findByText('暂无数据')).toBeInTheDocument()
  })

  it('shows the service failure', async () => {
    const service = { load: async () => Promise.reject(new Error('素材加载失败')) }
    render(<MaterialLibraryPage service={service} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('素材加载失败')
  })
})
