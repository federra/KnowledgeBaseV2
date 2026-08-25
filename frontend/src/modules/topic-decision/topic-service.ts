import {
  loadModuleOverview,
  type FetchClient,
  type ModuleService,
} from '../../shared/services/module-service'

export interface TopicCandidate {
  id: string
  title: string
  audience: string
  coreEmotion: string
  saturation: '低' | '中' | '高'
  signal: string
}

export interface TopicWorkspaceData {
  candidates: TopicCandidate[]
  selectedId: string | null
}

const topicCandidates: TopicCandidate[] = [
  {
    id: 'topic-001',
    title: '县城重启人生：被裁程序员回乡做AI助农',
    audience: '25—40岁返乡与职场人群',
    coreEmotion: '失序后的掌控感',
    saturation: '中',
    signal: '返乡叙事与AI焦虑正在跨平台汇合',
  },
  {
    id: 'topic-002',
    title: '银发恋爱侦探社：退休教师替姐妹识破情感骗局',
    audience: '女性与家庭共看人群',
    coreEmotion: '晚年主体性与情感补偿',
    saturation: '低',
    signal: '反诈议题高热，银发主角供给不足',
  },
  {
    id: 'topic-003',
    title: '凌晨三点的代驾联盟：城市边缘人的秘密互助',
    audience: '18—35岁夜间内容用户',
    coreEmotion: '孤独中的互相托举',
    saturation: '中',
    signal: '夜经济话题稳定，真实职业细节容易形成讨论',
  },
]

export function createTopicService(
  apiBaseUrl = '',
  fetcher: FetchClient = fetch,
): ModuleService<TopicWorkspaceData> {
  return {
    async load() {
      if (apiBaseUrl) {
        await loadModuleOverview(apiBaseUrl, 'topics', 'topic-decision', fetcher)
      }

      return {
        candidates: [...topicCandidates],
        selectedId: topicCandidates[0]?.id ?? null,
      }
    },
  }
}

export const topicService = createTopicService(import.meta.env.VITE_API_BASE_URL ?? '')
