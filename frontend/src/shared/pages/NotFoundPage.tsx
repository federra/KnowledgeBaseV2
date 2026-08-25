import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <section className="not-found surface">
      <p className="eyebrow">404</p>
      <h1 className="page-title">页面不存在</h1>
      <p className="page-intro">当前地址没有对应的工作模块，请返回选题决策。</p>
      <Link className="primary-button not-found-link" to="/topics">返回选题决策</Link>
    </section>
  )
}
