import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import DashboardLayout from './components/layout/DashboardLayout.jsx'
import { PAGE_TITLES } from './constants/index.js'
import { useDashboard } from './features/dashboard/useDashboard.js'
import { DASHBOARD_ROUTES } from './routes/dashboardRoutes.jsx'

export default function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const pathname = location.pathname.replace(/\/+$/, '') || '/'
  const activeRoute =
    DASHBOARD_ROUTES.find((route) => route.path === pathname) ??
    DASHBOARD_ROUTES[0]
  const setPage = (page) => {
    const route = DASHBOARD_ROUTES.find((entry) => entry.page === page)
    if (route) navigate(route.path)
  }
  const { state, actions } = useDashboard(activeRoute.page, setPage)

  return (
    <DashboardLayout
      page={activeRoute.page}
      pageTitle={PAGE_TITLES[activeRoute.page]}
      connectedAgent={state.connectedAgent}
      connection={state.connection}
      error={state.error}
      notice={state.notice}
      reveal={state.reveal}
      loading={state.loading}
      busy={state.busy}
      onPageChange={actions.setPage}
      onRefresh={actions.refresh}
      onDismissNotice={() => actions.setNotice('')}
      onDismissError={() => actions.setError('')}
      onDismissCredentials={() => actions.setReveal(null)}
    >
      <Routes>
        <Route path="/" element={<Navigate to="/overview" replace />} />
        {DASHBOARD_ROUTES.map(({ path, page, component: Page }) => (
          <Route
            element={<Page data={state} actions={actions} />}
            key={page}
            path={path}
          />
        ))}
        <Route path="*" element={<Navigate to="/overview" replace />} />
      </Routes>
    </DashboardLayout>
  )
}
