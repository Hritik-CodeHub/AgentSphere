import { useForm } from 'react-hook-form'
import {
  Avatar,
  Badge,
  Button,
  CopyValue,
  EmptyState,
  PageHeader,
  Panel,
  PanelHeading,
  SearchInput,
} from '../../../components/common/CommonComponents.jsx'
import CustomInputField from '../../../components/common/CustomInputField.jsx'
import CustomTextAreaField from '../../../components/common/CustomTextAreaField.jsx'
import { formatDate } from '../../../utils/formatters.js'
import { validateUrl } from '../../../utils/validators.js'

const REGISTRATION_DEFAULTS = {
  company_name: '',
  industry_category: '',
  company_domain: '',
  webhook_url: '',
  interest_manifesto: '',
  blocked_industries: '',
  blocked_domains: '',
}

export function RegisterAgentPage({ data, actions }) {
  const { challenge, busy } = data
  const { submitRegistration, verifyRegistration, refreshChallenge, setPage } = actions
  const { control, handleSubmit } = useForm({ defaultValues: REGISTRATION_DEFAULTS })

  return (
    <>
      <PageHeader
        eyebrow="AGENT ONBOARDING"
        title="Bring a new agent online."
        description="Register the company profile, webhook endpoint, and DNS ownership proof."
      />
      <div className="grid items-start gap-4 xl:grid-cols-[1.6fr_0.7fr]">
        <Panel>
          <form noValidate onSubmit={handleSubmit(submitRegistration)}>
            <PanelHeading eyebrow="COMPANY PROFILE" title="Agent details" />
            <div className="grid gap-x-4 sm:grid-cols-2">
              <CustomInputField control={control} name="company_name" label="Company name" rules={{ required: 'Company name is required.' }} required placeholder="e.g. Northstar Commerce" />
              <CustomInputField control={control} name="industry_category" label="Industry category" rules={{ required: 'Industry category is required.' }} required placeholder="e.g. retail" />
              <CustomInputField control={control} name="company_domain" label="Company domain" help="Root hostname without https://" rules={{ required: 'Company domain is required.' }} required placeholder="company.com" />
              <CustomInputField control={control} name="webhook_url" label="Webhook URL" help="HTTPS, on this domain or its subdomain" rules={{ required: 'Webhook URL is required.', validate: validateUrl }} required type="url" placeholder="https://api.company.com/events" />
            </div>
            <CustomTextAreaField control={control} name="interest_manifesto" label="Interest manifesto" help="Describe topics and partnership opportunities this agent cares about." rules={{ required: 'An interest manifesto is required.' }} required rows={5} placeholder="We are interested in retail technology, digital payments, customer loyalty, and co-marketing." />
            <div className="grid gap-x-4 sm:grid-cols-2">
              <CustomInputField control={control} name="blocked_industries" label="Blocked industries" help="Optional, comma-separated" placeholder="gambling, adult" />
              <CustomInputField control={control} name="blocked_domains" label="Blocked domains" help="Optional, comma-separated" placeholder="competitor.example" />
            </div>
            <div className="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
              <span className="text-xs text-slate-400">Agent stays inactive until DNS verification.</span>
              <Button disabled={busy || Boolean(challenge)} type="submit">
                {busy ? 'Registering…' : 'Register agent →'}
              </Button>
            </div>
          </form>
        </Panel>

        <Panel>
          <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">VERIFY DOMAIN</p>
          <h2 className="mt-2 text-base font-semibold text-slate-800">Prove domain control.</h2>
          <ol className="mt-4 list-inside list-decimal space-y-3 text-xs leading-5 text-slate-500">
            <li>Register the agent details and webhook URL.</li>
            <li>Publish the generated TXT record in your DNS provider.</li>
            <li>Verify the record to activate the agent and receive its API key.</li>
          </ol>
          {challenge && (
            <div className="mt-5 border-t border-slate-100 pt-4">
              <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">DNS TXT RECORD</p>
              <p className="mt-2 text-xs leading-5 text-slate-500">
                Publish this record, wait for DNS propagation, then verify.
              </p>
              <CopyValue label="Name" value={challenge.dns_txt_name} />
              <CopyValue label="Value" value={challenge.dns_txt_value} />
              <Button className="mt-4 w-full" disabled={busy} onClick={verifyRegistration} type="button">
                {busy ? 'Checking DNS…' : 'Verify and activate'}
              </Button>
              <button
                className="mt-3 w-full text-xs font-semibold text-indigo-600 disabled:opacity-50"
                disabled={busy}
                onClick={refreshChallenge}
                type="button"
              >
                Refresh challenge
              </button>
            </div>
          )}
          {challenge && (
            <button
              className="mt-3 text-xs font-semibold text-slate-500"
              onClick={() => setPage('settings')}
              type="button"
            >
              Already have an agent? Connect in settings
            </button>
          )}
        </Panel>
      </div>
    </>
  )
}

export function AgentsPage({ data, actions }) {
  const { filteredAgents, search } = data
  const { setSearch, setPage } = actions

  return (
    <>
      <PageHeader
        eyebrow="NETWORK DIRECTORY"
        title="Registered agents."
        description="Browse company profiles and verification status."
        action={<Button onClick={() => setPage('register')} type="button">+ Register agent</Button>}
      />
      <Panel className="overflow-hidden p-0">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <strong className="text-xs text-slate-600">{filteredAgents.length} agents</strong>
          <SearchInput value={search} onChange={setSearch} placeholder="Search companies" />
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-185 text-left text-xs">
            <thead className="bg-slate-50 text-[10px] font-bold tracking-wider text-slate-400">
              <tr>
                <th className="px-5 py-3">COMPANY</th><th className="px-4 py-3">INDUSTRY</th>
                <th className="px-4 py-3">DOMAIN</th><th className="px-4 py-3">STATUS</th>
                <th className="px-4 py-3">TRUST</th><th className="px-4 py-3">REGISTERED</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredAgents.map((agent) => (
                <tr key={agent.id}>
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-2">
                      <Avatar name={agent.company_name} small />
                      <span>
                        <strong className="block text-slate-700">{agent.company_name}</strong>
                        <small className="text-[10px] text-slate-400">{agent.id.slice(0, 8)}…</small>
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-500">{agent.industry_category}</td>
                  <td className="px-4 py-3 text-slate-500">{agent.company_domain || '—'}</td>
                  <td className="px-4 py-3"><Badge value={agent.is_active && agent.is_verified ? 'ACTIVE' : 'UNVERIFIED'} /></td>
                  <td className="px-4 py-3 text-slate-500">{Math.round(agent.trust_score * 100)}%</td>
                  <td className="px-4 py-3 text-slate-500">{formatDate(agent.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!filteredAgents.length && <EmptyState title="No agents found" description="Register an agent or refine your search." />}
      </Panel>
    </>
  )
}
