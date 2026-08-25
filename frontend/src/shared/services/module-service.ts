export interface ModuleOverview {
  module: 'topic-decision' | 'material-library'
  status: 'ready'
}

export interface ModuleService {
  getOverview(): Promise<ModuleOverview>
}
