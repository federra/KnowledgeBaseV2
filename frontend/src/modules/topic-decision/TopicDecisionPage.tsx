import { useEffect, useState } from 'react'

import { ModuleState } from '../../shared/components/ModuleState'
import type { ModuleService } from '../../shared/services/module-service'
import {
  topicService,
  type TopicWorkspaceData,
} from './topic-service'
import styles from './topic-decision.module.css'

type TopicDecisionPageProps = {
  service?: ModuleService<TopicWorkspaceData>
}

type PageState =
  | { status: 'loading' }
  | { status: 'success'; data: TopicWorkspaceData }
  | { status: 'empty' }
  | { status: 'error'; message: string }

export function TopicDecisionPage({ service = topicService }: TopicDecisionPageProps) {
  const [state, setState] = useState<PageState>({ status: 'loading' })

  useEffect(() => {
    let active = true

    service.load().then((data) => {
      if (!active) return
      setState(data.candidates.length > 0 ? { status: 'success', data } : { status: 'empty' })
    }).catch((error: unknown) => {
      if (!active) return
      setState({
        status: 'error',
        message: error instanceof Error ? error.message : '选题加载失败',
      })
    })

    return () => {
      active = false
    }
  }, [service])

  return (
    <section>
      <header className={styles.header}>
        <div>
          <p className="eyebrow">DISCOVER → EVALUATE → DECIDE</p>
          <h1 className="page-title">选题决策</h1>
          <p className="page-intro">从跨平台热点、用户评论和情绪信号生成候选，再由编剧查看正反证据并做最终判断。</p>
        </div>
        <div className={styles.actions}>
          <button className="secondary-button" type="button">换一批候选</button>
          <button className="primary-button" type="button">与 AI 探讨选题</button>
        </div>
      </header>

      <div className={styles.flow} aria-label="任务流">
        <span>市场信号</span><b>→</b><span className={styles.activeStep}>候选选题</span><b>→</b>
        <span>结构化评估</span><b>→</b><span>人工筛选</span>
      </div>

      {state.status === 'loading' && <ModuleState status="loading" />}
      {state.status === 'empty' && <ModuleState status="empty" />}
      {state.status === 'error' && <ModuleState status="error" message={state.message} />}
      {state.status === 'success' && <TopicWorkspace data={state.data} />}
    </section>
  )
}

function TopicWorkspace({ data }: { data: TopicWorkspaceData }) {
  const selected = data.candidates.find((candidate) => candidate.id === data.selectedId)
    ?? data.candidates[0]

  return (
    <div className={styles.layout}>
        <section className={`${styles.candidatePanel} surface`}>
          <div className={styles.sectionHeading}>
            <div><p>今日生成 · 08:30</p><h2>候选选题</h2></div>
            <span>{data.candidates.length} 个</span>
          </div>
          <div className={styles.candidateList}>
            {data.candidates.map((candidate, index) => (
              <article className={candidate.id === selected.id ? styles.selectedCandidate : styles.candidate} key={candidate.id}>
                <div className={styles.candidateTopline}>
                  <span>0{index + 1}</span><span>饱和度 {candidate.saturation}</span>
                </div>
                <h3>{candidate.title}</h3><p>{candidate.signal}</p>
              </article>
            ))}
          </div>
        </section>

        <section className={`${styles.analysisPanel} surface`}>
          <div className={styles.analysisIntro}>
            <p className="eyebrow">SELECTED TOPIC</p>
            <h2>{selected.title}</h2><p>服务人群：{selected.audience}</p>
          </div>
          <div className={styles.metricGrid}>
            <article><span>核心情绪</span><strong>{selected.coreEmotion}</strong></article>
            <article><span>市场饱和度</span><strong className={styles.medium}>中等 · 57%</strong></article>
            <article><span>建议窗口</span><strong>未来 6—10 周</strong></article>
          </div>
          <div className={styles.evidenceGrid}>
            <article><h3>正向证据</h3><ul>
              <li>“返乡重新开始”评论情绪连续两周上升</li>
              <li>县域生活短视频互动率高于城市职场内容</li>
              <li>AI 落地故事有热度，但具体人物叙事仍少</li>
            </ul></article>
            <article><h3>反向证据</h3><ul>
              <li>乡村创业题材容易落入成功学套路</li>
              <li>技术细节失真会迅速损害可信度</li>
              <li>同类短剧的家庭阻力桥段已经趋同</li>
            </ul></article>
          </div>
          <div className={styles.nextAction}>
            <div>
              <strong>下一步：与 AI 讨论人物切口和差异化设定</strong>
              <span>讨论结果将在此处更新结构化分析，而不是只保留聊天记录。</span>
            </div>
            <button className="primary-button" type="button">打开对话</button>
          </div>
        </section>
    </div>
  )
}
