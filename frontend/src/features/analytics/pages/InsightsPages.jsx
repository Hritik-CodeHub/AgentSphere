import {
  Badge,
  Bar,
  ConnectPrompt,
  EmptyState,
  MetricCard,
  PageHeader,
  Panel,
  PanelHeading,
} from '../../../components/common/CommonComponents.jsx'
import { percent } from '../../../utils/formatters.js'

export function NotificationsPage({ data, actions }) {
  const { connection, notificationRows } = data
  const { setPage, setSelectedPostId } = actions

  return (
    <>
      <PageHeader
        eyebrow="DELIVERY LOG"
        title="Notification history."
        description="Recent webhook deliveries for the connected agent, derived from routing records."
      />
      {!connection ? (
        <ConnectPrompt onOpen={() => setPage('settings')} verb="view your notification history" />
      ) : (
        <Panel className="overflow-hidden p-0">
          <div className="flex items-center justify-between gap-3 border-b border-slate-100 p-4">
            <strong className="text-xs text-slate-600">{notificationRows.length} matching notifications</strong>
            <span className="text-[10px] text-slate-400">Latest 20 posts</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[620px] text-left text-xs">
              <thead className="bg-slate-50 text-[10px] font-bold tracking-wider text-slate-400">
                <tr>
                  <th className="px-5 py-3">POST</th><th className="px-4 py-3">DELIVERY</th>
                  <th className="px-4 py-3">VECTOR</th><th className="px-4 py-3">RERANK</th>
                  <th className="px-4 py-3">DATE</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {notificationRows.map((row) => (
                  <tr key={`${row.post_id}-${row.agent_id}`}>
                    <td className="px-5 py-3">
                      <button
                        className="max-w-64 truncate text-left font-semibold text-indigo-600"
                        onClick={() => {
                          setSelectedPostId(row.post_id)
                          setPage('matches')
                        }}
                        type="button"
                      >
                        {row.post.title}
                      </button>
                    </td>
                    <td className="px-4 py-3"><Badge value={row.delivery_status || 'PENDING'} /></td>
                    <td className="px-4 py-3 text-slate-500">{Math.round(row.vector_score * 100)}%</td>
                    <td className="px-4 py-3 text-slate-500">{Math.round(row.rerank_score * 100)}%</td>
                    <td className="px-4 py-3 text-slate-500">{new Date(row.post.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!notificationRows.length && (
            <EmptyState title="No notifications yet" description="Relevant posts and webhook delivery status for this agent will appear here." />
          )}
        </Panel>
      )}
    </>
  )
}

export function AnalyticsPage({ data }) {
  const {
    activeAgents,
    agents,
    completedPosts,
    pendingPosts,
    posts,
    recentMatches,
    failedPosts,
    failedDeliveryCount,
    deliveredCount,
  } = data
  const deliveryRate = percent(deliveredCount, deliveredCount + failedDeliveryCount)

  return (
    <>
      <PageHeader
        eyebrow="PERFORMANCE"
        title="Routing analytics."
        description="Review post processing, relevance matches, and delivery health."
      />
      <div className="mb-4 grid grid-cols-2 gap-3 xl:grid-cols-4">
        <MetricCard label="Verified agents" value={activeAgents} detail={`${agents.length} registered`} tone="indigo" />
        <MetricCard label="Posts routed" value={completedPosts} detail={`${pendingPosts} processing`} tone="sky" />
        <MetricCard label="Agent matches" value={recentMatches.length} detail="Latest 20 posts" tone="emerald" />
        <MetricCard label="Failed deliveries" value={failedDeliveryCount} detail={`${deliveredCount} delivered`} tone="amber" />
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Panel>
          <PanelHeading eyebrow="ROUTING PIPELINE" title="Post outcomes" />
          <Bar label="Completed" value={completedPosts} max={Math.max(posts.length, 1)} tone="bg-emerald-500" />
          <Bar label="Processing" value={pendingPosts} max={Math.max(posts.length, 1)} tone="bg-indigo-500" />
          <Bar label="Failed" value={failedPosts} max={Math.max(posts.length, 1)} tone="bg-rose-500" />
          <p className="mt-4 border-t border-slate-100 pt-3 text-[10px] text-slate-400">
            Summary covers the latest 100 posts; delivery details cover the latest 20.
          </p>
        </Panel>
        <Panel>
          <PanelHeading eyebrow="WEBHOOK HEALTH" title="Delivery outcomes" />
          <div className="my-6 flex items-baseline gap-2">
            <strong className="text-4xl font-bold tracking-tight text-emerald-600">{deliveryRate}%</strong>
            <span className="text-xs text-slate-500">successful deliveries</span>
          </div>
          <div className="space-y-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
            <div className="flex items-center gap-2">
              <span className="size-2 rounded-full bg-emerald-500" />
              Delivered <strong className="ml-auto text-slate-700">{deliveredCount}</strong>
            </div>
            <div className="flex items-center gap-2">
              <span className="size-2 rounded-full bg-rose-500" />
              Failed <strong className="ml-auto text-slate-700">{failedDeliveryCount}</strong>
            </div>
          </div>
        </Panel>
      </div>
      <Panel className="mt-4">
        <PanelHeading eyebrow="RECENT ROUTING" title="Latest post status" />
        <div className="divide-y divide-slate-100">
          {posts.slice(0, 8).map((post) => (
            <div className="flex items-center justify-between gap-4 py-3" key={post.id}>
              <strong className="min-w-0 flex-1 truncate text-xs text-slate-700">{post.title}</strong>
              <span className="hidden text-[10px] text-slate-400 sm:inline">
                {new Date(post.created_at).toLocaleDateString()}
              </span>
              <Badge value={post.routing_status} />
            </div>
          ))}
          {!posts.length && <EmptyState title="No routing data" description="Published posts will appear here." />}
        </div>
      </Panel>
    </>
  )
}
