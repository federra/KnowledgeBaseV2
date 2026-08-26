import { BrowserRouter, MemoryRouter, Navigate, Route, Routes } from 'react-router-dom'

import { MaterialLibraryPage } from '../modules/material-library'
import { AISettingsPage } from '../modules/ai-settings'
import { TopicDecisionPage } from '../modules/topic-decision'
import { AppShell } from '../shared/layout/AppShell'
import { NotFoundPage } from '../shared/pages/NotFoundPage'

interface AppProps {
  initialPath?: string
}

function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<Navigate replace to="/topics" />} />
        <Route path="/topics" element={<TopicDecisionPage />} />
        <Route path="/materials" element={<MaterialLibraryPage />} />
        <Route path="/settings/ai" element={<AISettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}

export function App({ initialPath }: AppProps) {
  if (initialPath) {
    return (
      <MemoryRouter initialEntries={[initialPath]}>
        <AppRoutes />
      </MemoryRouter>
    )
  }

  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  )
}
