import type { FetchClient } from '../../shared/services/module-service'

export type SaturationLevel = 'low' | 'medium' | 'high'
export type CounterEvidenceStatus = 'found' | 'not_found' | 'insufficient'

export interface RankingBoardItem {
  recordId: string
  rank: number
  title: string
  summary: string
  metricDisplay: string
  sourceUrl: string | null
  collectedAt: string
  isDemo: boolean
}

export interface RankingBoard {
  boardType: string
  label: string
  items: RankingBoardItem[]
}

export interface SignalSummary {
  key: string
  audience: string
  primaryEmotion: string
  motherTheme: string
  rawSocialPoints: number
  rawContentPoints: number
  socialHeat: number
  contentHeat: number
  sampleCount: number
  evidenceRecordIds: string[]
}

export interface EvidenceRecord {
  recordId: string
  sourcePlatform: 'redfruit' | 'douyin'
  boardType: string
  rank: number
  title: string
  summary: string
  sourceUrl: string | null
  collectedAt: string
}

export interface MetricExplanation {
  metric: string
  value: number
  formula: string
  reasoning: string
  evidenceRecordIds: string[]
}

export interface TopicCandidate {
  id: string
  title: string
  audience: string
  primaryEmotion: string
  secondaryEmotion: string | null
  motherTheme: string
  narrativeMechanism: string
  protagonistIdentity: string
  currentConflict: string
  counterAction: string
  longTrack: string
  socialHeat: number
  contentHeat: number
  storyCompleteness: number
  evidenceCoverage: number
  saturationScore: number
  saturationLevel: SaturationLevel
  priorityScore: number
  futureWindow: string
  futureWindowReasoning: string
  metricExplanations: MetricExplanation[]
  positiveEvidence: EvidenceRecord[]
  negativeEvidence: EvidenceRecord[]
  counterEvidenceStatus: CounterEvidenceStatus
  similarWorks: string[]
}

export interface TopicWorkspaceData {
  status: 'ready' | 'empty'
  rankingBoards: RankingBoard[]
  signalSummaries: SignalSummary[]
  candidates: TopicCandidate[]
  selectedId: string | null
  calculationVersion: 'topic-mvp-v1'
  sourceHash: string
  generatedAt: string | null
  stale: boolean
  isDemo: boolean
}

export interface TopicService {
  load(): Promise<TopicWorkspaceData>
  rebuild(): Promise<TopicWorkspaceData>
}

interface RankingBoardItemPayload {
  record_id: string
  rank: number
  title: string
  summary: string
  metric_display: string
  source_url: string | null
  collected_at: string
  is_demo: boolean
}

interface RankingBoardPayload {
  board_type: string
  label: string
  items: RankingBoardItemPayload[]
}

interface SignalSummaryPayload {
  key: string
  audience: string
  primary_emotion: string
  mother_theme: string
  raw_social_points: number
  raw_content_points: number
  social_heat: number
  content_heat: number
  sample_count: number
  evidence_record_ids: string[]
}

interface EvidenceRecordPayload {
  record_id: string
  source_platform: 'redfruit' | 'douyin'
  board_type: string
  rank: number
  title: string
  summary: string
  source_url: string | null
  collected_at: string
}

interface MetricExplanationPayload {
  metric: string
  value: number
  formula: string
  reasoning: string
  evidence_record_ids: string[]
}

interface TopicCandidatePayload {
  id: string
  title: string
  audience: string
  primary_emotion: string
  secondary_emotion: string | null
  mother_theme: string
  narrative_mechanism: string
  protagonist_identity: string
  current_conflict: string
  counter_action: string
  long_track: string
  social_heat: number
  content_heat: number
  story_completeness: number
  evidence_coverage: number
  saturation_score: number
  saturation_level: SaturationLevel
  priority_score: number
  future_window: string
  future_window_reasoning: string
  metric_explanations: MetricExplanationPayload[]
  positive_evidence: EvidenceRecordPayload[]
  negative_evidence: EvidenceRecordPayload[]
  counter_evidence_status: CounterEvidenceStatus
  similar_works: string[]
}

interface TopicWorkspacePayload {
  status: 'ready' | 'empty'
  ranking_boards: RankingBoardPayload[]
  signal_summaries: SignalSummaryPayload[]
  candidates: TopicCandidatePayload[]
  selected_id: string | null
  calculation_version: 'topic-mvp-v1'
  source_hash: string
  generated_at: string | null
  stale: boolean
  is_demo: boolean
}

function mapEvidence(record: EvidenceRecordPayload): EvidenceRecord {
  return {
    recordId: record.record_id,
    sourcePlatform: record.source_platform,
    boardType: record.board_type,
    rank: record.rank,
    title: record.title,
    summary: record.summary,
    sourceUrl: record.source_url,
    collectedAt: record.collected_at,
  }
}

function mapWorkspace(payload: TopicWorkspacePayload): TopicWorkspaceData {
  return {
    status: payload.status,
    rankingBoards: payload.ranking_boards.map((board) => ({
      boardType: board.board_type,
      label: board.label,
      items: board.items.map((item) => ({
        recordId: item.record_id,
        rank: item.rank,
        title: item.title,
        summary: item.summary,
        metricDisplay: item.metric_display,
        sourceUrl: item.source_url,
        collectedAt: item.collected_at,
        isDemo: item.is_demo,
      })),
    })),
    signalSummaries: payload.signal_summaries.map((signal) => ({
      key: signal.key,
      audience: signal.audience,
      primaryEmotion: signal.primary_emotion,
      motherTheme: signal.mother_theme,
      rawSocialPoints: signal.raw_social_points,
      rawContentPoints: signal.raw_content_points,
      socialHeat: signal.social_heat,
      contentHeat: signal.content_heat,
      sampleCount: signal.sample_count,
      evidenceRecordIds: signal.evidence_record_ids,
    })),
    candidates: payload.candidates.map((candidate) => ({
      id: candidate.id,
      title: candidate.title,
      audience: candidate.audience,
      primaryEmotion: candidate.primary_emotion,
      secondaryEmotion: candidate.secondary_emotion,
      motherTheme: candidate.mother_theme,
      narrativeMechanism: candidate.narrative_mechanism,
      protagonistIdentity: candidate.protagonist_identity,
      currentConflict: candidate.current_conflict,
      counterAction: candidate.counter_action,
      longTrack: candidate.long_track,
      socialHeat: candidate.social_heat,
      contentHeat: candidate.content_heat,
      storyCompleteness: candidate.story_completeness,
      evidenceCoverage: candidate.evidence_coverage,
      saturationScore: candidate.saturation_score,
      saturationLevel: candidate.saturation_level,
      priorityScore: candidate.priority_score,
      futureWindow: candidate.future_window,
      futureWindowReasoning: candidate.future_window_reasoning,
      metricExplanations: candidate.metric_explanations.map((metric) => ({
        metric: metric.metric,
        value: metric.value,
        formula: metric.formula,
        reasoning: metric.reasoning,
        evidenceRecordIds: metric.evidence_record_ids,
      })),
      positiveEvidence: candidate.positive_evidence.map(mapEvidence),
      negativeEvidence: candidate.negative_evidence.map(mapEvidence),
      counterEvidenceStatus: candidate.counter_evidence_status,
      similarWorks: candidate.similar_works,
    })),
    selectedId: payload.selected_id,
    calculationVersion: payload.calculation_version,
    sourceHash: payload.source_hash,
    generatedAt: payload.generated_at,
    stale: payload.stale,
    isDemo: payload.is_demo,
  }
}

async function readError(response: Response, fallback: string): Promise<Error> {
  try {
    const payload = await response.json() as { detail?: { message?: unknown } }
    if (typeof payload.detail?.message === 'string') {
      return new Error(payload.detail.message)
    }
  } catch {
    // The fallback below also handles non-JSON upstream errors.
  }
  return new Error(`${fallback}：${response.status}`)
}

export function createTopicService(
  apiBaseUrl = '/api/v1',
  fetcher: FetchClient = fetch,
): TopicService {
  const baseUrl = apiBaseUrl.replace(/\/$/, '')

  async function request(path: '/topics/workspace' | '/topics/rebuild', init?: RequestInit) {
    const response = await fetcher(`${baseUrl}${path}`, {
      ...init,
      headers: { Accept: 'application/json', ...init?.headers },
    })
    if (!response.ok) {
      throw await readError(response, path.endsWith('rebuild') ? '重新分析失败' : '选题加载失败')
    }
    return mapWorkspace(await response.json() as TopicWorkspacePayload)
  }

  return {
    load: () => request('/topics/workspace'),
    rebuild: () => request('/topics/rebuild', { method: 'POST' }),
  }
}

export const topicService = createTopicService(import.meta.env.VITE_API_BASE_URL ?? '/api/v1')
