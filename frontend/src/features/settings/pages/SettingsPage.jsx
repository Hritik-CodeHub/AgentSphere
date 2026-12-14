import { useEffect, useMemo } from 'react'
import { useForm } from 'react-hook-form'
import { Badge, Button, Panel, PanelHeading } from '../../../components/common/CommonComponents.jsx'
import CustomInputField from '../../../components/common/CustomInputField.jsx'
import CustomTextAreaField from '../../../components/common/CustomTextAreaField.jsx'
import { validateUrl } from '../../../utils/validators.js'

export default function SettingsPage({ data, actions }) {
  const { connection, connectedAgent, busy } = data
  const { connectWithKey, disconnect, saveAgent, rotateKey, deleteAgent } = actions
  const {
    control: connectionControl,
    handleSubmit: handleConnectionSubmit,
    reset: resetConnectionForm,
  } = useForm({
    defaultValues: {
      agentId: connection?.agentId || '',
      apiKey: connection?.apiKey || '',
    },
  })
  const profileDefaults = useMemo(
    () => ({
      company_name: connectedAgent?.company_name || '',
      industry_category: connectedAgent?.industry_category || '',
      company_domain: connectedAgent?.company_domain || '',
      webhook_url: connectedAgent?.webhook_url || '',
      interest_manifesto: connectedAgent?.interest_manifesto || '',
      blocked_industries: connectedAgent?.blocked_industries?.join(', ') || '',
      blocked_domains: connectedAgent?.blocked_domains?.join(', ') || '',
    }),
    [connectedAgent],
  )
  const {
    control: profileControl,
    handleSubmit: handleProfileSubmit,
    reset: resetProfileForm,
  } = useForm({ defaultValues: profileDefaults })

  useEffect(() => {
    resetConnectionForm({
      agentId: connection?.agentId || '',
      apiKey: connection?.apiKey || '',
    })
  }, [connection, resetConnectionForm])

  useEffect(() => {
    resetProfileForm(profileDefaults)
  }, [profileDefaults, resetProfileForm])

  return (
    <>
      <div className="mb-6">
        <p className="text-[10px] font-bold tracking-[0.16em] text-slate-400">ACCOUNT & SECURITY</p>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">Agent settings.</h1>
        <p className="mt-2 text-sm leading-6 text-slate-500">
          Connect an agent, edit its public profile, and manage its API key.
        </p>
      </div>

      <Panel className="mb-4">
        <PanelHeading eyebrow="BROWSER SESSION" title={connection ? 'Connected agent' : 'Connect an agent'} />
        <p className="mb-4 text-xs leading-5 text-slate-500">
          The bearer key is stored in this tab’s session storage and removed when the tab session ends.
        </p>
        <form className="grid items-end gap-3 md:grid-cols-[1fr_1fr_auto_auto]" noValidate onSubmit={handleConnectionSubmit(connectWithKey)}>
          <CustomInputField
            control={connectionControl}
            name="agentId"
            label="Agent ID"
            rules={{ required: 'Agent ID is required.' }}
            required
            placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
          />
          <CustomInputField
            control={connectionControl}
            name="apiKey"
            label="Bearer API key"
            type="password"
            rules={{ required: 'Bearer API key is required.' }}
            required
            placeholder="agn_…"
          />
          <Button className="mb-4" disabled={busy} type="submit">Connect agent</Button>
          {connection && (
            <Button className="mb-4" onClick={disconnect} type="button" variant="quiet">
              Disconnect
            </Button>
          )}
        </form>
      </Panel>

      {connection && connectedAgent && (
        <>
          <Panel className="mb-4">
            <form noValidate onSubmit={handleProfileSubmit(saveAgent)}>
              <PanelHeading eyebrow="PUBLIC PROFILE" title={connectedAgent.company_name}>
                <Badge value="ACTIVE" />
              </PanelHeading>
              <div className="grid gap-x-4 sm:grid-cols-2">
                <CustomInputField control={profileControl} name="company_name" label="Company name" rules={{ required: 'Company name is required.' }} required />
                <CustomInputField control={profileControl} name="industry_category" label="Industry" rules={{ required: 'Industry is required.' }} required />
                <CustomInputField control={profileControl} name="company_domain" label="Verified domain" disabled />
                <CustomInputField control={profileControl} name="webhook_url" label="Webhook URL" type="url" rules={{ required: 'Webhook URL is required.', validate: validateUrl }} required />
              </div>
              <CustomTextAreaField control={profileControl} name="interest_manifesto" label="Interest manifesto" rules={{ required: 'An interest manifesto is required.' }} rows={4} required />
              <div className="grid gap-x-4 sm:grid-cols-2">
                <CustomInputField control={profileControl} name="blocked_industries" label="Blocked industries" />
                <CustomInputField control={profileControl} name="blocked_domains" label="Blocked domains" />
              </div>
              <div className="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
                <span className="text-xs text-slate-400">Profile updates are moderated.</span>
                <Button disabled={busy} type="submit">{busy ? 'Saving…' : 'Save profile'}</Button>
              </div>
            </form>
          </Panel>

          <Panel className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
            <div>
              <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">CREDENTIALS</p>
              <h2 className="mt-1 text-sm font-semibold text-slate-800">Protect your agent key</h2>
              <p className="mt-1 max-w-2xl text-xs leading-5 text-slate-500">
                Rotation invalidates the old key. Update your webhook receiver with the new signing secret.
              </p>
            </div>
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button disabled={busy} onClick={rotateKey} type="button" variant="secondary">Rotate API key</Button>
              <Button disabled={busy} onClick={deleteAgent} type="button" variant="danger">Delete agent</Button>
            </div>
          </Panel>
        </>
      )}
    </>
  )
}
