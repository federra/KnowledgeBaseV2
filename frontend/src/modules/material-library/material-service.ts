import {
  loadModuleOverview,
  type FetchClient,
  type ModuleService,
} from '../../shared/services/module-service'

export interface MaterialRecord {
  id: string
  title: string
  sourceType: '视频' | '剧本' | '小说'
  status: '待解析' | '解析中' | '已完成'
  createdAt: string
  knowledgeCount: number
}

export interface MaterialWorkspaceData {
  records: MaterialRecord[]
}

const materialRecords: MaterialRecord[] = [
  { id: 'material-001', title: '《长夜便利店》全 24 集视频', sourceType: '视频', status: '已完成', createdAt: '2026-08-25 09:20', knowledgeCount: 38 },
  { id: 'material-002', title: '都市逆袭短剧样本集', sourceType: '剧本', status: '解析中', createdAt: '2026-08-25 08:45', knowledgeCount: 0 },
  { id: 'material-003', title: '县城青年题材小说合集', sourceType: '小说', status: '待解析', createdAt: '2026-08-24 17:30', knowledgeCount: 0 },
]

export function createMaterialService(
  apiBaseUrl = '',
  fetcher: FetchClient = fetch,
): ModuleService<MaterialWorkspaceData> {
  return {
    async load() {
      if (apiBaseUrl) {
        await loadModuleOverview(apiBaseUrl, 'materials', 'material-library', fetcher)
      }

      return { records: [...materialRecords] }
    },
  }
}

export const materialService = createMaterialService(import.meta.env.VITE_API_BASE_URL ?? '')
