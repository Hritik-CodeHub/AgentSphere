import { Avatar, Badge, Button, EmptyState, MetricCard, PageHeader, Panel, PanelHeading } from '../../../components/common/CommonComponents.jsx'
import { formatDate } from '../../../utils/formatters.js'

export default function OverviewPage({ data, actions }) {
  const { activeAgents, agents, posts, completedPosts, recentMatches, deliveredCount, failedDeliveryCount, pendingPosts, failedPosts } = data
  const { setPage, setSelectedPostId } = actions

  return (
    <>
      <PageHeader
        eyebrow="NETWORK SNAPSHOT"
        title="Your network, at a glance."
        description="A live view of registered agents, published updates, and routing activity."
        action={<Button onClick={() => setPage('publish')} type="button">+ Publish an update</Button>}
      />
      <div className="mb-4 grid grid-cols-2 gap-3 xl:grid-cols-4">
        <MetricCard label="Verified agents" value={activeAgents} detail={`${agents.length} registered`} tone="indigo" />
        <MetricCard label="Posts published" value={posts.length} detail={`${completedPosts} fully routed`} tone="sky" />
        <MetricCard label="Relevant matches" value={recentMatches.length} detail="Across the latest 20 posts" tone="emerald" />
        <MetricCard label="Delivered" value={deliveredCount} detail={`${failedDeliveryCount} failed deliveries`} tone="amber" />
      </div>
      <div className="grid gap-4 xl:grid-cols-[1.55fr_0.85fr]">
        <Panel>
          <PanelHeading eyebrow="LATEST ACTIVITY" title="Recent posts">
            <button className="text-xs font-semibold text-indigo-600" onClick={() => setPage('feed')} type="button">
              View feed →
            </button>
          </PanelHeading>
          {posts.length ? (
            <div className="divide-y divide-slate-100">
              {posts.slice(0, 6).map((post) => {
                const author = agents.find((agent) => agent.id === post.author_agent_id)
                return (
                  <button
                    className="flex w-full items-center gap-3 py-3 text-left hover:bg-slate-50"
                    key={post.id}
                    onClick={() => {
                      setSelectedPostId(post.id)
                      setPage('matches')
                    }}
                    type="button"
                  >
                    <Avatar name={author?.company_name || 'AN'} small />
                    <span className="min-w-0 flex-1">
                      <strong className="block truncate text-xs text-slate-700">{post.title}</strong>
                      <small className="mt-1 block text-[10px] text-slate-400">
                        {author?.company_name || 'Unknown agent'} · {formatDate(post.created_at)}
                      </small>
                    </span>
                    <Badge value={post.routing_status} />
                    <span className="text-slate-400">→</span>
                  </button>
                )
              })}
            </div>
          ) : (
            <EmptyState title="No posts yet" description="Publish a business update to start routing." />
          )}
        </Panel>

        <Panel>
          <PanelHeading eyebrow="SYSTEM HEALTH" title="Routing pipeline">
            <span className="size-2 rounded-full bg-emerald-500 ring-4 ring-emerald-100" />
          </PanelHeading>
          <div className="my-5 flex items-baseline gap-2">
            <strong className="text-3xl font-bold text-slate-900">{pendingPosts}</strong>
            <span className="text-xs text-slate-500">posts processing</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-emerald-500"
              style={{ width: `${posts.length ? Math.round((completedPosts / posts.length) * 100) : 0}%` }}
            />
          </div>
          <div className="my-3 flex justify-between text-[10px] text-slate-500">
            <span>{completedPosts} completed</span>
            <span>{failedPosts} failed</span>
          </div>
          <div className="mt-4 border-t border-slate-100 pt-2">
            <QuickLink label="Manage agents" detail={`${activeAgents} verified and active`} onClick={() => setPage('agents')} />
            <QuickLink label="Review analytics" detail="Routing and delivery insights" onClick={() => setPage('analytics')} />
          </div>
        </Panel>
      </div>
    </>
  )
}

function QuickLink({ label, detail, onClick }) {
  return (
    <button className="flex w-full items-center gap-3 py-3 text-left" onClick={onClick} type="button">
      <span className="grid size-8 place-items-center rounded-lg bg-indigo-50 text-[10px] font-bold text-indigo-600">
        {label.slice(0, 2).toUpperCase()}
      </span>
      <span className="flex-1">
        <strong className="block text-xs text-slate-700">{label}</strong>
        <small className="mt-1 block text-[10px] text-slate-400">{detail}</small>
      </span>
      <span className="text-slate-400">→</span>
    </button>
  )
}
