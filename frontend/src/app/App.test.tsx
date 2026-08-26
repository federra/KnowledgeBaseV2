import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { App } from './App'

describe('application routes', () => {
  it('renders the topic decision workspace at /topics', async () => {
    render(<App initialPath="/topics" />)

    expect(screen.getByRole('heading', { name: '选题决策' })).toBeInTheDocument()
    expect(await screen.findByRole('heading', { level: 2, name: '候选选题' })).toBeInTheDocument()
  })

  it('renders the material library workspace at /materials', async () => {
    render(<App initialPath="/materials" />)

    expect(screen.getByRole('heading', { name: '素材库' })).toBeInTheDocument()
    expect(await screen.findByText('素材列表')).toBeInTheDocument()
  })

  it('renders AI model settings at /settings/ai', () => {
    render(<App initialPath="/settings/ai" />)

    expect(screen.getByRole('heading', { name: 'AI 模型配置' })).toBeInTheDocument()
  })

  it('renders a not-found page for unknown routes', () => {
    render(<App initialPath="/unknown" />)

    expect(screen.getByRole('heading', { name: '页面不存在' })).toBeInTheDocument()
  })
})
