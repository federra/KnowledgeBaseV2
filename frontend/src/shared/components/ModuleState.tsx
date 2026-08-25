import type { ReactNode } from 'react'

type ModuleStateProps =
  | { status: 'loading' }
  | { status: 'empty' }
  | { status: 'error'; message: string }
  | { status: 'success'; children: ReactNode }

export function ModuleState(props: ModuleStateProps) {
  if (props.status === 'loading') {
    return <div className="module-state" role="status">正在加载</div>
  }

  if (props.status === 'empty') {
    return <div className="module-state">暂无数据</div>
  }

  if (props.status === 'error') {
    return <div className="module-state module-state-error" role="alert">{props.message}</div>
  }

  return <>{props.children}</>
}
