import { materialRecords } from './material-service'
import styles from './material-library.module.css'

export function MaterialLibraryPage() {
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

      <section className={`${styles.library} surface`}>
        <div className={styles.toolbar}>
          <div><p>共 {materialRecords.length} 项</p><h2>素材列表</h2></div>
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
              {materialRecords.map((record) => (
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
    </section>
  )
}
