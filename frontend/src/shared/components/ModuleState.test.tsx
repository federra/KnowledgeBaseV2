import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ModuleState } from './ModuleState'

describe('ModuleState', () => {
  it('announces loading work', () => {
    render(<ModuleState status="loading" />)
    expect(screen.getByRole('status')).toHaveTextContent('正在加载')
  })

  it('shows an empty state', () => {
    render(<ModuleState status="empty" />)
    expect(screen.getByText('暂无数据')).toBeInTheDocument()
  })

  it('shows the supplied failure reason', () => {
    render(<ModuleState message="素材解析失败" status="error" />)
    expect(screen.getByRole('alert')).toHaveTextContent('素材解析失败')
  })

  it('renders successful content', () => {
    render(<ModuleState status="success"><span>已生成候选</span></ModuleState>)
    expect(screen.getByText('已生成候选')).toBeInTheDocument()
  })
})
