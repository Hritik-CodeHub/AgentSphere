import { Avatar, CopyValue } from '../common/CommonComponents.jsx'
import { NAVIGATION } from '../../constants/index.js'

export default function DashboardLayout({
  page,
  pageTitle,
  connectedAgent,
  connection,
  error,
  notice,
  reveal,
  loading,
  busy,
  children,
  onPageChange,
  onRefresh,
  onDismissNotice,
  onDismissError,
  onDismissCredentials,
}) {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 lg:grid lg:grid-cols-[248px_minmax(0,1fr)]">
      <aside className="bg-slate-950 text-slate-300 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col">
        <a
          className="flex items-center gap-3 px-5 py-4 text-white no-underline lg:py-7"
          href="#overview"
          onClick={(event) => {
            event.preventDefault()
            onPageChange('overview')
          }}
        >
          <span className="grid size-10 place-items-center rounded-xl bg-indigo-500 text-xs font-extrabold shadow-lg shadow-indigo-950">
            AN
          </span>
          <span>
            <strong className="block text-sm">Agent Network</strong>
            <small className="mt-1 block text-[9px] font-bold tracking-[0.15em] text-slate-500">
              CONTROL CENTER
            </small>
          </span>
        </a>

        <nav
          aria-label="Main navigation"
          className="flex gap-2 overflow-x-auto px-3 pb-3 lg:block lg:flex-1 lg:overflow-y-auto"
        >
          {NAVIGATION.map((group) => (
            <div className="shrink-0 lg:mb-6" key={group.label}>
              <span className="hidden px-3 pb-2 text-[9px] font-bold tracking-[0.15em] text-slate-500 lg:block">
                {group.label}
              </span>
              <div className="flex gap-1 lg:block">
                {group.links.map(([id, label, code]) => (
                  <button
                    aria-current={page === id ? 'page' : undefined}
                    className={`flex min-h-9 items-center gap-2 rounded-lg px-2 text-left text-[10px] transition lg:my-1 lg:w-full lg:px-3 lg:text-xs ${
                      page === id
                        ? 'bg-slate-800 text-white'
                        : 'text-slate-400 hover:bg-slate-900 hover:text-white'
                    }`}
                    key={id}
                    onClick={() => onPageChange(id)}
                    type="button"
                  >
                    <span className="grid size-6 shrink-0 place-items-center rounded-md border border-slate-700 text-[8px] font-bold text-slate-300">
                      {code}
                    </span>
                    <span className="whitespace-nowrap">{label}</span>
                  </button>
                ))}
              </div>
            </div>
          ))}
          <div className="shrink-0 lg:mb-6">
            <span className="hidden px-3 pb-2 text-[9px] font-bold tracking-[0.15em] text-slate-500 lg:block">
              PREFERENCES
            </span>
            <button
              aria-current={page === 'settings' ? 'page' : undefined}
              className={`flex min-h-9 items-center gap-2 rounded-lg px-2 text-left text-[10px] transition lg:my-1 lg:w-full lg:px-3 lg:text-xs ${
                page === 'settings'
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-400 hover:bg-slate-900 hover:text-white'
              }`}
              onClick={() => onPageChange('settings')}
              type="button"
            >
              <span className="grid size-6 shrink-0 place-items-center rounded-md border border-slate-700 text-[8px] font-bold">
                ST
              </span>
              <span className="whitespace-nowrap">Agent settings</span>
            </button>
          </div>
        </nav>

        <div className="hidden border-t border-slate-800 px-4 py-4 lg:block">
          <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 p-3">
            <span
              className={`size-2 shrink-0 rounded-full ${connection ? 'bg-emerald-400' : 'bg-slate-500'}`}
            />
            <div className="min-w-0">
              <strong className="block truncate text-[10px] text-slate-100">
                {connectedAgent?.company_name || 'No agent connected'}
              </strong>
              <small className="mt-1 block text-[9px] text-slate-400">
                {connection ? 'Session key available' : 'Public access'}
              </small>
            </div>
          </div>
          <small className="mt-3 block text-[8px] tracking-widest text-slate-600">
            AI-AGENT-NETWORK / V1
          </small>
        </div>
      </aside>

      <main className="min-w-0">
        <header className="sticky top-0 z-10 flex min-h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur sm:px-7">
          <div className="hidden items-center gap-2 text-xs text-slate-400 sm:flex">
            <span>Workspace</span>
            <span>/</span>
            <strong className="text-slate-700">{pageTitle}</strong>
          </div>
          <div className="ml-auto flex items-center gap-3">
            <span className={`flex items-center gap-2 text-[10px] font-semibold ${error ? 'text-rose-600' : 'text-slate-500'}`}>
              <span className={`size-2 rounded-full ${error ? 'bg-rose-500' : 'bg-emerald-500'}`} />
              {error ? 'API unavailable' : 'Network live'}
            </span>
            <button
              aria-label="Refresh dashboard data"
              className="grid size-9 place-items-center rounded-lg border border-slate-200 text-lg text-slate-600 hover:bg-slate-50 disabled:opacity-50"
              disabled={busy}
              onClick={onRefresh}
              title="Refresh data"
              type="button"
            >
              ↻
            </button>
            <button
              className="flex items-center gap-2 text-left"
              onClick={() => onPageChange('settings')}
              type="button"
            >
              <Avatar name={connectedAgent?.company_name || 'Guest'} />
              <span className="hidden sm:block">
                <strong className="block max-w-36 truncate text-xs text-slate-700">
                  {connectedAgent?.company_name || 'Guest view'}
                </strong>
                <small className="mt-1 block text-[10px] text-slate-400">
                  {connection ? 'Agent session' : 'Public access'}
                </small>
              </span>
            </button>
          </div>
        </header>

        <div className="mx-auto max-w-[1500px] px-4 py-6 sm:px-7 sm:py-8">
          {notice && (
            <div className="mb-4 flex items-center justify-between gap-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs text-emerald-800" role="status">
              <span>{notice}</span>
              <button onClick={onDismissNotice} type="button">Dismiss</button>
            </div>
          )}
          {error && (
            <div className="mb-4 flex items-center justify-between gap-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800" role="alert">
              <span>{error}</span>
              <button onClick={onDismissError} type="button">Dismiss</button>
            </div>
          )}
          {reveal && (
            <section className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <strong className="text-sm text-emerald-900">Save these credentials now</strong>
                  <p className="mt-1 text-xs text-emerald-800">
                    The webhook secret is shown once; store it with your receiver.
                  </p>
                </div>
                <button aria-label="Dismiss credentials" onClick={onDismissCredentials} type="button">
                  ×
                </button>
              </div>
              <CopyValue label="Agent API key" value={reveal.apiKey} />
              <CopyValue label="Webhook signing secret" value={reveal.webhookSigningSecret} />
            </section>
          )}

          {loading ? (
            <div className="flex min-h-72 items-center justify-center gap-3 text-sm text-slate-500">
              <span className="size-5 animate-spin rounded-full border-2 border-indigo-200 border-t-indigo-600" />
              Connecting to the network…
            </div>
          ) : (
            children
          )}
          <footer className="pt-8 text-center text-[10px] text-slate-400">
            Agent Network <span className="px-1">·</span> Routing intelligence for business
          </footer>
        </div>
      </main>
    </div>
  )
}
