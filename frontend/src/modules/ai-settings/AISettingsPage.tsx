import { type FormEvent, useEffect, useState } from 'react'

import { ModuleState } from '../../shared/components/ModuleState'
import {
  aiSettingsService,
  type AISettingsData,
  type AISettingsService,
} from './ai-settings-service'
import styles from './ai-settings.module.css'

interface AISettingsPageProps {
  service?: AISettingsService
}

type PageState =
  | { status: 'loading' }
  | { status: 'success'; data: AISettingsData }
  | { status: 'error'; message: string }

export function AISettingsPage({ service = aiSettingsService }: AISettingsPageProps) {
  const [state, setState] = useState<PageState>({ status: 'loading' })
  const [baseUrl, setBaseUrl] = useState('')
  const [model, setModel] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [timeoutSeconds, setTimeoutSeconds] = useState(60)
  const [actionMessage, setActionMessage] = useState('')
  const [busyAction, setBusyAction] = useState<'save' | 'test' | null>(null)

  useEffect(() => {
    let active = true
    service.loadSettings().then((data) => {
      if (!active) return
      setState({ status: 'success', data })
      setBaseUrl(data.baseUrl ?? '')
      setModel(data.model ?? '')
      setTimeoutSeconds(data.timeoutSeconds)
    }).catch((error: unknown) => {
      if (!active) return
      setState({
        status: 'error',
        message: error instanceof Error ? error.message : '配置加载失败',
      })
    })
    return () => { active = false }
  }, [service])

  async function save(event: FormEvent) {
    event.preventDefault()
    setBusyAction('save')
    setActionMessage('')
    try {
      const data = await service.saveSettings({
        provider: 'openai_compatible',
        baseUrl,
        model,
        ...(apiKey ? { apiKey } : {}),
        timeoutSeconds,
      })
      setState({ status: 'success', data })
      setApiKey('')
      setActionMessage('配置已保存')
    } catch (error) {
      setActionMessage(error instanceof Error ? error.message : '配置保存失败')
    } finally {
      setBusyAction(null)
    }
  }

  async function testConnection() {
    setBusyAction('test')
    setActionMessage('')
    try {
      const result = await service.testConnection()
      setActionMessage(`${result.message} · ${result.latencyMs}ms`)
    } catch (error) {
      setActionMessage(error instanceof Error ? error.message : '连接测试失败')
    } finally {
      setBusyAction(null)
    }
  }

  return (
    <section>
      <header className={styles.header}>
        <div>
          <p className="eyebrow">SYSTEM SETTINGS</p>
          <h1 className="page-title">AI 模型配置</h1>
          <p className="page-intro">配置 OpenAI-compatible 服务。密钥只保存在后端，不会回传到页面。</p>
        </div>
      </header>

      {state.status === 'loading' && <ModuleState status="loading" />}
      {state.status === 'error' && <ModuleState status="error" message={state.message} />}
      {state.status === 'success' && (
        <form className={`${styles.form} surface`} onSubmit={save}>
          <div className={styles.statusRow}>
            <div>
              <span className={styles.statusLabel}>当前状态</span>
              <strong>{state.data.apiKeyConfigured ? '已配置' : '未配置'}</strong>
            </div>
            <span className={styles.source}>来源：{sourceLabel(state.data.source)}</span>
          </div>

          {!state.data.writable && (
            <p className={styles.readonly}>生产环境为只读，请通过部署环境变量或 Secret Manager 配置。</p>
          )}

          <div className={styles.grid}>
            <label>
              <span>服务类型</span>
              <select disabled value="openai_compatible"><option>OpenAI-compatible</option></select>
            </label>
            <label>
              <span>Base URL</span>
              <input disabled={!state.data.writable} onChange={(event) => setBaseUrl(event.target.value)} required type="url" value={baseUrl} />
            </label>
            <label>
              <span>模型名</span>
              <input disabled={!state.data.writable} onChange={(event) => setModel(event.target.value)} required value={model} />
            </label>
            <label>
              <span>API Key</span>
              <input
                aria-label="API Key"
                autoComplete="new-password"
                disabled={!state.data.writable}
                onChange={(event) => setApiKey(event.target.value)}
                placeholder={state.data.apiKeyConfigured ? '已配置；留空表示不修改' : '请输入 API Key'}
                type="password"
                value={apiKey}
              />
            </label>
            <label>
              <span>超时秒数</span>
              <input disabled={!state.data.writable} max={300} min={5} onChange={(event) => setTimeoutSeconds(Number(event.target.value))} type="number" value={timeoutSeconds} />
            </label>
          </div>

          <div className={styles.actions}>
            {actionMessage && <p aria-live="polite">{actionMessage}</p>}
            <button className="secondary-button" disabled={busyAction !== null || !state.data.apiKeyConfigured} onClick={testConnection} type="button">
              {busyAction === 'test' ? '正在测试' : '测试连接'}
            </button>
            {state.data.writable && (
              <button className="primary-button" disabled={busyAction !== null} type="submit">
                {busyAction === 'save' ? '正在保存' : '保存配置'}
              </button>
            )}
          </div>
        </form>
      )}
    </section>
  )
}

function sourceLabel(source: AISettingsData['source']) {
  if (source === 'environment') return '部署环境'
  if (source === 'local') return '本地配置'
  return '尚未配置'
}
