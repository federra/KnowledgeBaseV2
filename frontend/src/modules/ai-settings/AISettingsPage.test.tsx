import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { AISettingsPage } from './AISettingsPage'
import type { AISettingsData, AISettingsService } from './ai-settings-service'

const configuredSettings: AISettingsData = {
  provider: 'openai_compatible',
  baseUrl: 'https://example.com/v1',
  model: 'test-model',
  timeoutSeconds: 60,
  apiKeyConfigured: true,
  source: 'local',
  writable: true,
}

function createService(overrides: Partial<AISettingsService> = {}): AISettingsService {
  return {
    loadSettings: async () => configuredSettings,
    saveSettings: async () => configuredSettings,
    testConnection: async () => ({ ok: true, message: '连接成功', latencyMs: 20 }),
    ...overrides,
  }
}

describe('AISettingsPage', () => {
  it('shows configuration state without rendering the stored API key', async () => {
    render(<AISettingsPage service={createService()} />)

    expect(await screen.findByText('已配置')).toBeInTheDocument()
    expect(screen.getByLabelText('API Key')).toHaveValue('')
    expect(screen.queryByDisplayValue('test-secret')).not.toBeInTheDocument()
  })

  it('saves edits and clears the API key input', async () => {
    let savedApiKey: string | undefined
    const service = createService({
      saveSettings: async (update) => {
        savedApiKey = update.apiKey
        return configuredSettings
      },
    })
    render(<AISettingsPage service={service} />)
    await screen.findByDisplayValue('test-model')

    fireEvent.change(screen.getByLabelText('API Key'), { target: { value: 'new-secret' } })
    fireEvent.click(screen.getByRole('button', { name: '保存配置' }))

    await waitFor(() => expect(savedApiKey).toBe('new-secret'))
    expect(screen.getByLabelText('API Key')).toHaveValue('')
    expect(screen.getByText('配置已保存')).toBeInTheDocument()
  })

  it('tests the active connection and displays latency', async () => {
    render(<AISettingsPage service={createService()} />)
    await screen.findByDisplayValue('test-model')

    fireEvent.click(screen.getByRole('button', { name: '测试连接' }))

    expect(await screen.findByText('连接成功 · 20ms')).toBeInTheDocument()
  })

  it('shows service failures', async () => {
    render(
      <AISettingsPage
        service={createService({ loadSettings: async () => Promise.reject(new Error('配置加载失败')) })}
      />,
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('配置加载失败')
  })
})
