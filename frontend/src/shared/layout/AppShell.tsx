import { NavLink, Outlet } from 'react-router-dom'

const navigation = [
  { to: '/topics', label: '选题决策', number: '01' },
  { to: '/materials', label: '素材库', number: '02' },
  { to: '/settings/ai', label: '系统设置', number: '03' },
]

export function AppShell() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-mark" aria-hidden="true">K</div>
        <div>
          <p className="brand-kicker">CONTENT INTELLIGENCE</p>
          <p className="brand-name">创作知识库</p>
        </div>
        <nav className="main-navigation" aria-label="主导航">
          {navigation.map((item) => (
            <NavLink
              className={({ isActive }) => (isActive ? 'nav-link nav-link-active' : 'nav-link')}
              key={item.to}
              to={item.to}
            >
              <span>{item.number}</span>{item.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-note">
          <strong>协作框架 v0.1</strong>
          <span>结论可追溯，知识可调用</span>
        </div>
      </aside>
      <main className="workspace"><Outlet /></main>
    </div>
  )
}
