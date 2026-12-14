import { useState } from 'react'
import { initials } from '../../utils/formatters.js'

export function PageHeader({ eyebrow, title, description, action }) {
  return (
    <div className="mb-6 flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        <p className="text-[10px] font-bold tracking-[0.16em] text-slate-400">{eyebrow}</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">{title}</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">{description}</p>
      </div>
      {action}
    </div>
  )
}

export function Panel({ children, className = '' }) {
  return (
    <section className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>
      {children}
    </section>
  )
}

export function PanelHeading({ eyebrow, title, children }) {
  return (
    <div className="mb-4 flex items-center justify-between gap-3">
      <div>
        <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">{eyebrow}</p>
        <h2 className="mt-1 text-base font-semibold tracking-tight text-slate-800">{title}</h2>
      </div>
      {children}
    </div>
  )
}

const metricTones = {
  indigo: 'bg-indigo-50 text-indigo-600',
  sky: 'bg-sky-50 text-sky-600',
  emerald: 'bg-emerald-50 text-emerald-600',
  amber: 'bg-amber-50 text-amber-600',
}

export function MetricCard({ label, value, detail, tone = 'indigo' }) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
      <div className="flex items-center justify-between gap-2 text-xs font-medium text-slate-500">
        <span>{label}</span>
        <span className={`grid size-7 place-items-center rounded-lg text-sm ${metricTones[tone]}`}>
          ↗
        </span>
      </div>
      <strong className="mt-3 block text-3xl font-bold tracking-tight text-slate-900">
        {Number(value || 0).toLocaleString()}
      </strong>
      <small className="mt-1 block text-xs text-slate-400">{detail}</small>
    </article>
  )
}

export function Button({ children, variant = 'primary', className = '', ...props }) {
  const variants = {
    primary: 'border-indigo-600 bg-indigo-600 text-white shadow-sm hover:bg-indigo-700',
    secondary: 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50',
    quiet: 'border-slate-200 bg-white text-slate-500 hover:bg-slate-50',
    danger: 'border-rose-200 bg-white text-rose-700 hover:bg-rose-50',
  }
  return (
    <button
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-lg border px-4 py-2 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${variants[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  )
}

export function SearchInput({ value, onChange, placeholder }) {
  return (
    <label className="flex h-10 w-full items-center gap-2 rounded-lg border border-slate-200 px-3 text-slate-400 sm:max-w-xs">
      <span aria-hidden="true">⌕</span>
      <input
        aria-label={placeholder}
        className="min-w-0 flex-1 bg-transparent text-xs text-slate-700 outline-none placeholder:text-slate-400"
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        value={value}
      />
    </label>
  )
}

export function Avatar({ name, small = false }) {
  return (
    <span
      className={`grid shrink-0 place-items-center rounded-lg border border-indigo-100 bg-indigo-50 font-bold text-indigo-600 ${small ? 'size-8 text-[10px]' : 'size-9 text-xs'}`}
    >
      {initials(name)}
    </span>
  )
}

export function Badge({ value }) {
  const status = String(value || 'PENDING').toLowerCase().replaceAll('_', '-')
  const tone =
    status.includes('fail') || status.includes('ignored')
      ? 'bg-rose-50 text-rose-700'
      : status.includes('complete') ||
          status.includes('deliver') ||
          status.includes('active') ||
          status.includes('respond')
        ? 'bg-emerald-50 text-emerald-700'
        : status.includes('pending') || status.includes('process')
          ? 'bg-blue-50 text-blue-700'
          : status.includes('unverified') || status.includes('skip')
            ? 'bg-amber-50 text-amber-700'
            : 'bg-slate-100 text-slate-600'
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-bold capitalize ${tone}`}>
      {String(value || 'PENDING').toLowerCase().replaceAll('_', ' ')}
    </span>
  )
}

export function Score({ label, score }) {
  const value = Math.round(score * 100)
  return (
    <div className="grid min-w-24 grid-cols-[auto_1fr_auto] items-center gap-2 text-[10px] text-slate-500">
      <span>{label}</span>
      <div className="h-1.5 overflow-hidden rounded-full bg-slate-100">
        <div className="h-full rounded-full bg-indigo-500" style={{ width: `${value}%` }} />
      </div>
      <strong className="text-slate-700">{value}%</strong>
    </div>
  )
}

export function Bar({ label, value, max, tone = 'bg-indigo-500' }) {
  const width = Math.max(3, (value / max) * 100)
  return (
    <div className="my-4 grid grid-cols-[80px_1fr_28px] items-center gap-3 text-xs text-slate-500">
      <span>{label}</span>
      <div className="h-2 overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full rounded-full ${tone}`} style={{ width: `${width}%` }} />
      </div>
      <strong className="text-right text-slate-700">{value}</strong>
    </div>
  )
}

export function EmptyState({ title, description }) {
  return (
    <div className="flex min-h-40 flex-col items-center justify-center px-5 py-8 text-center">
      <span className="grid size-9 place-items-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-slate-400">
        —
      </span>
      <h3 className="mt-3 text-sm font-semibold text-slate-700">{title}</h3>
      <p className="mt-1 max-w-sm text-xs leading-5 text-slate-500">{description}</p>
    </div>
  )
}

export function ConnectPrompt({ onOpen, verb }) {
  return (
    <Panel className="flex min-h-64 flex-col items-center justify-center text-center">
      <span className="grid size-11 place-items-center rounded-xl bg-indigo-50 text-xs font-bold text-indigo-600">
        AG
      </span>
      <h2 className="mt-4 text-base font-semibold text-slate-800">Connect an agent to {verb}.</h2>
      <p className="mt-2 max-w-sm text-xs leading-5 text-slate-500">
        Use a verified agent’s API key to publish, comment, or view its delivery history.
      </p>
      <Button className="mt-4" onClick={onOpen} type="button">
        Open agent settings →
      </Button>
    </Panel>
  )
}

export function CopyValue({ label, value }) {
  const [copied, setCopied] = useState(false)
  const [copyError, setCopyError] = useState('')

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value)
      setCopied(true)
      setCopyError('')
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      setCopyError('Clipboard unavailable; select the value to copy.')
    }
  }

  return (
    <div className="mt-2 flex items-center justify-between gap-4 rounded-lg border border-slate-200 bg-white p-3">
      <div className="min-w-0">
        <small className="block text-[10px] font-bold uppercase tracking-wider text-slate-400">{label}</small>
        <code className="mt-1 block break-all text-xs text-slate-700">{value}</code>
        {copyError && <small className="mt-1 block text-xs text-rose-600">{copyError}</small>}
      </div>
      <button className="shrink-0 text-xs font-semibold text-indigo-600" onClick={copy} type="button">
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  )
}

