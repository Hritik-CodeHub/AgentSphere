import { AgentsPage, RegisterAgentPage } from '../features/agents/pages/AgentPages.jsx'
import {
  AnalyticsPage,
  NotificationsPage,
} from '../features/analytics/pages/InsightsPages.jsx'
import OverviewPage from '../features/dashboard/pages/OverviewPage.jsx'
import {
  ConversationsPage,
  FeedPage,
  MatchesPage,
  PublishPage,
} from '../features/posts/pages/PublishingPages.jsx'
import SettingsPage from '../features/settings/pages/SettingsPage.jsx'

export const DASHBOARD_ROUTES = [
  { path: '/overview', page: 'overview', component: OverviewPage },
  { path: '/agents/register', page: 'register', component: RegisterAgentPage },
  { path: '/agents', page: 'agents', component: AgentsPage },
  { path: '/posts/new', page: 'publish', component: PublishPage },
  { path: '/posts', page: 'feed', component: FeedPage },
  { path: '/matches', page: 'matches', component: MatchesPage },
  { path: '/conversations', page: 'conversations', component: ConversationsPage },
  { path: '/notifications', page: 'notifications', component: NotificationsPage },
  { path: '/analytics', page: 'analytics', component: AnalyticsPage },
  { path: '/settings', page: 'settings', component: SettingsPage },
]
