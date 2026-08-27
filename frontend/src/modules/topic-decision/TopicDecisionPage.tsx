import { useEffect, useMemo, useState } from 'react'

import { ModuleState } from '../../shared/components/ModuleState'
import {
  topicService,
  type EvidenceRecord,
  type RankingBoard,
  type SaturationLevel,
  type TopicCandidate,
  type TopicService,
  type TopicWorkspaceData,
} from './topic-service'
import styles from './topic-decision.module.css'

type TopicDecisionPageProps = {
  service?: TopicService
}

type PageState =
  | { status: 'loading' }
  | { status: 'success'; data: TopicWorkspaceData }
  | { status: 'error'; message: string }

type Filters = {
  audience: string
  emotion: string
  motherTheme: string
  saturation: '' | SaturationLevel
  futureWindow: string
}

const emptyFilters: Filters = {
  audience: '',
  emotion: '',
  motherTheme: '',
  saturation: '',
  futureWindow: '',
}

const saturationLabels: Record<SaturationLevel, string> = {
  low: '低',
  medium: '中',
  high: '高',
}

const candidatesPerPage = 5

export function TopicDecisionPage({ service = topicService }: TopicDecisionPageProps) {
  const [state, setState] = useState<PageState>({ status: 'loading' })
  const [rebuilding, setRebuilding] = useState(false)
  const [rebuildError, setRebuildError] = useState<string | null>(null)
  const [chatOpen, setChatOpen] = useState(false)

  useEffect(() => {
    let active = true

    service.load().then((data) => {
      if (active) setState({ status: 'success', data })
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

  async function rebuild() {
    setRebuilding(true)
    setRebuildError(null)
    try {
      setState({ status: 'success', data: await service.rebuild() })
    } catch (error) {
      setRebuildError(error instanceof Error ? error.message : '重新分析失败')
    } finally {
      setRebuilding(false)
    }
  }

  return (
    <section>
      <header className={styles.header}>
        <div>
          <p className="eyebrow">SIGNAL → INSIGHT → DECISION</p>
          <h1 className="page-title">选题决策</h1>
          <p className="page-intro">从跨平台榜单中识别用户情绪与时代母题，生成有依据、可筛选、可解释的候选选题。</p>
        </div>
        <div className={styles.actions}>
          <button
            className="secondary-button"
            disabled={rebuilding || state.status !== 'success'}
            onClick={() => void rebuild()}
            type="button"
          >
            {rebuilding ? '正在分析…' : '重新分析'}
          </button>
          <button className="primary-button" onClick={() => setChatOpen(true)} type="button">
            与 AI 探讨选题
          </button>
        </div>
      </header>

      <div className={styles.flow} aria-label="任务流">
        <span>识别情绪</span><b>→</b><span>提炼母题</span><b>→</b>
        <span className={styles.activeStep}>筛选候选</span><b>→</b><span>分析选题</span><b>→</b><span>查看证据</span>
      </div>

      {rebuildError && <div className={styles.errorBanner} role="alert">重新分析未完成：{rebuildError}。已保留上一次结果。</div>}
      {state.status === 'loading' && <ModuleState status="loading" />}
      {state.status === 'error' && <ModuleState status="error" message={state.message} />}
      {state.status === 'success' && <TopicWorkspace data={state.data} />}

      {chatOpen && <TopicChat onClose={() => setChatOpen(false)} />}
    </section>
  )
}

function TopicWorkspace({ data }: { data: TopicWorkspaceData }) {
  const [activeBoardType, setActiveBoardType] = useState(data.rankingBoards[0]?.boardType ?? '')
  const [filters, setFilters] = useState<Filters>(emptyFilters)
  const [selectedId, setSelectedId] = useState(data.selectedId)
  const [candidatePage, setCandidatePage] = useState(0)

  const candidates = useMemo(() => data.candidates.filter((candidate) => (
    (!filters.audience || candidate.audience === filters.audience)
    && (!filters.emotion || candidate.primaryEmotion === filters.emotion)
    && (!filters.motherTheme || candidate.motherTheme === filters.motherTheme)
    && (!filters.saturation || candidate.saturationLevel === filters.saturation)
    && (!filters.futureWindow || candidate.futureWindow === filters.futureWindow)
  )), [data.candidates, filters])

  const candidatePageCount = Math.ceil(candidates.length / candidatesPerPage)
  const currentCandidatePage = Math.min(candidatePage, Math.max(candidatePageCount - 1, 0))
  const visibleCandidates = candidates.slice(
    currentCandidatePage * candidatesPerPage,
    (currentCandidatePage + 1) * candidatesPerPage,
  )
  const selected = visibleCandidates.find((candidate) => candidate.id === selectedId) ?? visibleCandidates[0]
  const activeBoard = data.rankingBoards.find((board) => board.boardType === activeBoardType)
    ?? data.rankingBoards[0]

  function updateFilters(nextFilters: Filters) {
    setFilters(nextFilters)
    setCandidatePage(0)
    setSelectedId(null)
  }

  return (
    <div className={styles.workspace}>
      <div className={styles.dataNotice}>
        <div>
          <strong>{data.isDemo ? '当前使用演示数据' : '当前使用正式数据'}</strong>
          <span>{data.generatedAt ? `最近分析：${formatDate(data.generatedAt)}` : '尚未执行 AI 分析'}</span>
        </div>
        <div>
          <span>口径 {data.calculationVersion}</span>
          {data.stale && <strong className={styles.stale}>源数据已变化，建议重新分析</strong>}
        </div>
      </div>

      <div className={styles.signalOverview}>
        <SignalPanel index="01" kind="emotion" signals={data.signalSummaries} />
        <SignalPanel index="02" kind="theme" signals={data.signalSummaries} />
      </div>

      <section className={`${styles.section} surface`}>
        <SectionHeading index="03" title="候选选题" description="每次展示5个候选；可按人群、情绪、母题和市场状态筛选。" />
        <CandidateFilters candidates={data.candidates} filters={filters} onChange={updateFilters} />
        {data.candidates.length === 0 ? (
          <div className={styles.inlineEmpty}><strong>尚未生成候选选题</strong><span>配置 AI 模型后点击“重新分析”。</span></div>
        ) : candidates.length === 0 ? (
          <div className={styles.inlineEmpty}><strong>没有符合当前条件的选题</strong><button type="button" onClick={() => updateFilters(emptyFilters)}>重置筛选</button></div>
        ) : (
          <>
            <div className={styles.candidateList} aria-label="候选选题列表">
              {visibleCandidates.map((candidate, index) => (
                <button
                  aria-pressed={candidate.id === selected?.id}
                  className={candidate.id === selected?.id ? styles.selectedCandidate : styles.candidate}
                  data-testid="candidate-card"
                  key={candidate.id}
                  onClick={() => setSelectedId(candidate.id)}
                  type="button"
                >
                  <span className={styles.candidateTopline}>
                    <b>{String(currentCandidatePage * candidatesPerPage + index + 1).padStart(2, '0')}</b>
                    <em>优先级 {candidate.priorityScore}</em>
                  </span>
                  <strong className={styles.candidateTitle}>{candidate.title}</strong>
                  <span className={styles.candidateTags}><i>{candidate.audience}</i><i>{candidate.primaryEmotion}</i></span>
                  <span className={styles.candidateTheme}>母题 · {candidate.motherTheme}</span>
                  <span className={styles.candidateMeta}>饱和度 {saturationLabels[candidate.saturationLevel]} · {candidate.futureWindow}</span>
                </button>
              ))}
            </div>
            {candidatePageCount > 1 && (
              <div className={styles.pagination}>
                <button className="secondary-button" disabled={currentCandidatePage === 0} onClick={() => setCandidatePage(currentCandidatePage - 1)} type="button">上一组候选</button>
                <span>第 {currentCandidatePage + 1} / {candidatePageCount} 组</span>
                <button className="secondary-button" disabled={currentCandidatePage === candidatePageCount - 1} onClick={() => setCandidatePage(currentCandidatePage + 1)} type="button">下一组候选</button>
              </div>
            )}
          </>
        )}
      </section>

      {selected && (
        <section className={`${styles.section} surface`}>
          <SectionHeading index="04" title="选题分析" description="选中候选卡后，在这里查看故事结构、指标口径和正反证据。" />
          <CandidateDetail candidate={selected} />
        </section>
      )}

      <section className={`${styles.section} surface`}>
        <SectionHeading index="05" title="原始榜单与来源" description="回看系统实际读取的各类 TOP10，核对候选结论的原始事实。" />
        <RankingBoards boards={data.rankingBoards} activeBoard={activeBoard} onSelect={setActiveBoardType} />
      </section>
    </div>
  )
}

function SignalPanel({
  index,
  kind,
  signals,
}: {
  index: string
  kind: 'emotion' | 'theme'
  signals: TopicWorkspaceData['signalSummaries']
}) {
  const isEmotion = kind === 'emotion'
  return (
    <section className={`${styles.section} surface`}>
      <SectionHeading
        index={index}
        title={isEmotion ? '情绪信号' : '时代母题'}
        description={isEmotion ? '观察用户当下最强烈的情绪需求。' : '观察情绪背后反复出现的社会命题。'}
      />
      {signals.length > 0 ? (
        <div className={styles.signalGrid}>
          {signals.map((signal) => (
            <article className={styles.signalCard} key={`${kind}-${signal.key}`}>
              <div className={styles.signalTopline}><span>{signal.audience}</span><b>{signal.sampleCount}条证据</b></div>
              <h3>{isEmotion ? signal.primaryEmotion : signal.motherTheme}</h3>
              <p className={styles.signalRelation}>{isEmotion ? `关联母题：${signal.motherTheme}` : `关联情绪：${signal.primaryEmotion}`}</p>
              <div className={styles.heatPair}>
                <span>社会热度 {signal.socialHeat}</span>
                <span>内容热度 {signal.contentHeat}</span>
              </div>
            </article>
          ))}
        </div>
      ) : <div className={styles.inlineEmpty}>{isEmotion ? '尚未生成情绪信号' : '尚未生成时代母题'}</div>}
    </section>
  )
}

function SectionHeading({ index, title, description }: { index: string; title: string; description: string }) {
  return (
    <div className={styles.sectionHeading}>
      <span>{index}</span>
      <div><h2>{title}</h2><p>{description}</p></div>
    </div>
  )
}

function RankingBoards({
  boards,
  activeBoard,
  onSelect,
}: {
  boards: RankingBoard[]
  activeBoard: RankingBoard | undefined
  onSelect: (boardType: string) => void
}) {
  if (!activeBoard) return <div className={styles.inlineEmpty}>暂无榜单数据</div>

  return (
    <div>
      <div className={styles.boardTabs} role="tablist" aria-label="榜单类型">
        {boards.map((board) => (
          <button
            aria-selected={board.boardType === activeBoard.boardType}
            className={board.boardType === activeBoard.boardType ? styles.activeTab : ''}
            key={board.boardType}
            onClick={() => onSelect(board.boardType)}
            role="tab"
            type="button"
          >
            {board.label}<small>{board.items.length}</small>
          </button>
        ))}
      </div>
      <div className={styles.rankingTable}>
        <div className={styles.rankingHeader}><span>排名</span><span>榜单内容</span><span>榜单指标</span><span>原始来源</span></div>
        {activeBoard.items.map((item) => (
          <article data-testid="ranking-row" className={styles.rankingRow} key={item.recordId}>
            <b>{String(item.rank).padStart(2, '0')}</b>
            <div><strong>{item.title}</strong><p>{item.summary}</p></div>
            <span>{item.metricDisplay}</span>
            {item.sourceUrl ? <a href={item.sourceUrl} rel="noreferrer" target="_blank">查看来源</a> : <small>暂无公开链接</small>}
          </article>
        ))}
      </div>
    </div>
  )
}

function CandidateFilters({
  candidates,
  filters,
  onChange,
}: {
  candidates: TopicCandidate[]
  filters: Filters
  onChange: (filters: Filters) => void
}) {
  const unique = (values: string[]) => [...new Set(values)]
  return (
    <div className={styles.filters}>
      <FilterSelect label="人群筛选" value={filters.audience} values={unique(candidates.map((item) => item.audience))} onChange={(audience) => onChange({ ...filters, audience })} />
      <FilterSelect label="情绪筛选" value={filters.emotion} values={unique(candidates.map((item) => item.primaryEmotion))} onChange={(emotion) => onChange({ ...filters, emotion })} />
      <FilterSelect label="母题筛选" value={filters.motherTheme} values={unique(candidates.map((item) => item.motherTheme))} onChange={(motherTheme) => onChange({ ...filters, motherTheme })} />
      <label><span>饱和度筛选</span><select value={filters.saturation} onChange={(event) => onChange({ ...filters, saturation: event.target.value as Filters['saturation'] })}><option value="">全部</option><option value="low">低</option><option value="medium">中</option><option value="high">高</option></select></label>
      <FilterSelect label="未来窗口筛选" value={filters.futureWindow} values={unique(candidates.map((item) => item.futureWindow))} onChange={(futureWindow) => onChange({ ...filters, futureWindow })} />
      <button className="secondary-button" type="button" onClick={() => onChange(emptyFilters)}>重置筛选</button>
    </div>
  )
}

function FilterSelect({ label, value, values, onChange }: { label: string; value: string; values: string[]; onChange: (value: string) => void }) {
  return (
    <label><span>{label}</span><select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)}><option value="">全部</option>{values.map((item) => <option key={item} value={item}>{label.replace('筛选', '')}：{item}</option>)}</select></label>
  )
}

function CandidateDetail({ candidate }: { candidate: TopicCandidate }) {
  return (
    <article className={styles.detailPanel} data-testid="candidate-analysis">
      <div className={styles.detailHeader}>
        <div className={styles.detailTitle}>
          <span>当前分析选题</span>
          <h3>{candidate.title}</h3>
          <p>服务人群：{candidate.audience} · 核心情绪：{candidate.primaryEmotion}{candidate.secondaryEmotion ? ` / ${candidate.secondaryEmotion}` : ''} · 时代母题：{candidate.motherTheme}</p>
        </div>
        <div className={styles.detailScore}><span>优先级评分</span><strong>{candidate.priorityScore}</strong></div>
      </div>

      <div className={styles.storyGrid}>
        <DetailItem label="主角身份" value={candidate.protagonistIdentity} />
        <DetailItem label="叙事机制" value={candidate.narrativeMechanism} />
        <DetailItem label="当前冲突" value={candidate.currentConflict} />
        <DetailItem label="反击动作" value={candidate.counterAction} />
        <DetailItem label="长线方向" value={candidate.longTrack} wide />
      </div>

      <div className={styles.metricGrid}>
        <Metric label="社会热度" value={candidate.socialHeat} />
        <Metric label="内容热度" value={candidate.contentHeat} />
        <Metric label="故事完整度" value={candidate.storyCompleteness} />
        <Metric label="证据覆盖" value={candidate.evidenceCoverage} />
        <Metric label={`市场饱和度 · ${saturationLabels[candidate.saturationLevel]}`} value={candidate.saturationScore} />
      </div>

      <div className={styles.futureWindow}>
        <span>建议窗口</span><strong>{candidate.futureWindow}</strong><p>{candidate.futureWindowReasoning}</p>
      </div>

      <details className={styles.explanation} open>
        <summary>查看指标计算与推理口径</summary>
        {candidate.metricExplanations.map((metric) => (
          <div key={metric.metric}>
            <strong>{metricName(metric.metric)} · {metric.value}</strong>
            <code>{metric.formula}</code>
            <p>{metric.reasoning}</p>
          </div>
        ))}
      </details>

      <div className={styles.evidenceGrid}>
        <EvidenceList title="正向证据" records={candidate.positiveEvidence} empty="暂无正向证据" />
        <EvidenceList title="反向证据" records={candidate.negativeEvidence} empty={counterEvidenceText(candidate.counterEvidenceStatus)} negative />
      </div>
    </article>
  )
}

function DetailItem({ label, value, wide = false }: { label: string; value: string; wide?: boolean }) {
  return <div className={wide ? styles.wide : ''}><span>{label}</span><strong>{value}</strong></div>
}

function Metric({ label, value }: { label: string; value: number }) {
  return <div><span>{label}</span><strong>{value}</strong><i><b style={{ width: `${value}%` }} /></i></div>
}

function EvidenceList({ title, records, empty, negative = false }: { title: string; records: EvidenceRecord[]; empty: string; negative?: boolean }) {
  return (
    <section className={negative ? styles.negativeEvidence : styles.positiveEvidence}>
      <h3>{title}</h3>
      {records.length > 0 ? records.map((record) => (
        <article key={record.recordId}>
          <span>{record.sourcePlatform === 'douyin' ? '抖音' : '红果'} · TOP {record.rank}</span>
          <strong>{record.title}</strong><p>{record.summary}</p>
          {record.sourceUrl && <a href={record.sourceUrl} rel="noreferrer" target="_blank">回看原始证据 ↗</a>}
        </article>
      )) : <p>{empty}</p>}
    </section>
  )
}

function TopicChat({ onClose }: { onClose: () => void }) {
  return (
    <div className={styles.chatBackdrop} role="presentation" onMouseDown={onClose}>
      <aside aria-label="与 AI 探讨选题" className={styles.chatPanel} onMouseDown={(event) => event.stopPropagation()}>
        <header><div><strong>与 AI 探讨选题</strong><span>讨论将用于补充下一轮结构化分析</span></div><button aria-label="关闭对话" onClick={onClose} type="button">×</button></header>
        <div className={styles.chatBody}>
          <p>你可以补充目标人群、想表达的情绪、禁用套路或具体创作约束。</p>
          <div><b>AI</b><span>这版 MVP 已预留对话入口。对话接口和结果回写将在后续版本接入，当前不会伪造 AI 回复。</span></div>
        </div>
        <footer><textarea aria-label="选题讨论内容" placeholder="例如：我想做面向县城女性、强调边界感，但不要复仇套路……" /><button className="primary-button" disabled type="button">发送（待接入）</button></footer>
      </aside>
    </div>
  )
}

function metricName(metric: string) {
  const labels: Record<string, string> = {
    social_heat: '社会热度',
    content_heat: '内容热度',
    story_completeness: '故事完整度',
    evidence_coverage: '证据覆盖',
    saturation_score: '市场饱和度',
    priority_score: '优先级',
  }
  return labels[metric] ?? metric
}

function counterEvidenceText(status: TopicCandidate['counterEvidenceStatus']) {
  if (status === 'not_found') return '本批数据未发现明确反向证据，不代表现实中不存在。'
  if (status === 'insufficient') return '当前数据不足以判断反向证据。'
  return '已发现反向证据，请结合具体内容判断。'
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}
