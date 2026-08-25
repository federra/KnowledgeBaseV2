import { useEffect, useState } from 'react'

import { ModuleState } from '../../shared/components/ModuleState'
import type { ModuleService } from '../../shared/services/module-service'
import {
  materialService,
  type MaterialWorkspaceData,
} from './material-service'
import styles from './material-library.module.css'

type MaterialLibraryPageProps = {
  service?: ModuleService<MaterialWorkspaceData>
}

type PageState =
  | { status: 'loading' }
  | { status: 'success'; data: MaterialWorkspaceData }
  | { status: 'empty' }
  | { status: 'error'; message: string }

export function MaterialLibraryPage({ service = materialService }: MaterialLibraryPageProps) {
  const [state, setState] = useState<PageState>({ status: 'loading' })

  useEffect(() => {
    let active = true

    service.load().then((data) => {
      if (!active) return
      setState(data.records.length > 0 ? { status: 'success', data } : { status: 'empty' })
    }).catch((error: unknown) => {
      if (!active) return
      setState({
        status: 'error',
        message: error instanceof Error ? error.message : '素材加载失败',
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
          <p className="eyebrow">INGEST → PARSE → TRACE</p>
          <h1 className="page-title">素材库</h1>
          <p className="page-intro">管理进入知识链路的原始视频、剧本和小说，并追踪解析状态、来源和沉淀结果。</p>
        </div>
        <button className="primary-button" type="button">上传素材</button>
      </header>

      {state.status === 'loading' && <ModuleState status="loading" />}
      {state.status === 'empty' && <ModuleState status="empty" />}
      {state.status === 'error' && <ModuleState status="error" message={state.message} />}
      {state.status === 'success' && <MaterialWorkspace data={state.data} />}
    </section>
  )
}

function MaterialWorkspace({ data }: { data: MaterialWorkspaceData }) {
  return (
    <section className={`${styles.library} surface`}>
        <div className={styles.toolbar}>
          <div><p>共 {data.records.length} 项</p><h2>素材列表</h2></div>
          <div className={styles.filters} aria-label="素材筛选">
            <label><span>类型</span><select defaultValue="全部"><option>全部</option><option>视频</option><option>剧本</option><option>小说</option></select></label>
            <label><span>状态</span><select defaultValue="全部"><option>全部</option><option>待解析</option><option>解析中</option><option>已完成</option></select></label>
            <label><span>搜索</span><input aria-label="搜索素材" placeholder="输入作品或文件名" /></label>
          </div>
        </div>

        <div className={styles.tableWrap}>
          <table>
            <thead><tr><th>作品 / 素材</th><th>类型</th><th>解析状态</th><th>知识条目</th><th>创建时间</th><th><span className={styles.visuallyHidden}>操作</span></th></tr></thead>
            <tbody>
              {data.records.map((record) => (
                <tr key={record.id}>
                  <td><strong>{record.title}</strong><small>{record.id}</small></td>
                  <td>{record.sourceType}</td>
                  <td><span className={styles.status} data-status={record.status}>{record.status}</span></td>
                  <td>{record.knowledgeCount || '—'}</td><td>{record.createdAt}</td>
                  <td><button className={styles.detailButton} type="button">查看详情</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className={styles.flowNote}>
          <strong>页面怎样支撑任务流</strong>
          <span>上传素材 → 查看解析进度 → 进入作品拆解 → 下钻原始时间码 → 确认可复用知识</span>
        </div>
    </section>
  )
}
