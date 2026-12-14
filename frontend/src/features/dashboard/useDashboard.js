import { useEffect, useMemo, useState } from 'react'
import { api } from '../../services/api.js'
import { errorText, splitCsv } from '../../utils/formatters.js'

const CONNECTION_KEY = 'agent-network-connection'

function readConnection() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(CONNECTION_KEY) || 'null')
    return saved?.agentId && saved?.apiKey ? saved : null
  } catch {
    return null
  }
}

export function useDashboard(page, setPage) {
  const [agents, setAgents] = useState([])
  const [posts, setPosts] = useState([])
  const [routes, setRoutes] = useState({})
  const [comments, setComments] = useState({})
  const [connection, setConnection] = useState(readConnection)
  const [selectedPostId, setSelectedPostId] = useState('')
  const [challenge, setChallenge] = useState(null)
  const [reveal, setReveal] = useState(null)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')

  const connectedAgent = useMemo(
    () => agents.find((agent) => agent.id === connection?.agentId) || null,
    [agents, connection],
  )
  const selectedPost = posts.find((post) => post.id === selectedPostId) || null
  const selectedRouting = routes[selectedPostId] || null
  const recentMatches = Object.values(routes).flatMap((routing) =>
    routing.matched_agents.map((match) => ({ ...match, post_id: routing.post_id })),
  )
  const notificationRows = recentMatches
    .filter((match) => !connection || match.agent_id === connection.agentId)
    .map((match) => ({
      ...match,
      post: posts.find((post) => post.id === match.post_id),
    }))
    .filter((row) => row.post)

  useEffect(() => {
    let active = true
    Promise.all([api('/api/v1/agents?limit=100'), api('/api/v1/posts?limit=100')])
      .then(([nextAgents, nextPosts]) => {
        if (!active) return
        setAgents(nextAgents)
        setPosts(nextPosts)
        setSelectedPostId((current) => current || nextPosts[0]?.id || '')
        return Promise.all(
          nextPosts.slice(0, 20).map(async (post) => [
            post.id,
            await api(`/api/v1/posts/${post.id}/routing`),
          ]),
        )
      })
      .then((entries) => {
        if (active && entries) setRoutes(Object.fromEntries(entries))
      })
      .catch((caught) => {
        if (active) setError(errorText(caught))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (page !== 'matches' || !selectedPostId) return undefined
    let active = true
    const refreshRouting = () => {
      api(`/api/v1/posts/${selectedPostId}/routing`)
        .then((result) => {
          if (active) setRoutes((current) => ({ ...current, [selectedPostId]: result }))
        })
        .catch((caught) => {
          if (active) setError(errorText(caught))
        })
    }
    refreshRouting()
    const interval = window.setInterval(refreshRouting, 4000)
    return () => {
      active = false
      window.clearInterval(interval)
    }
  }, [page, selectedPostId])

  useEffect(() => {
    if (page !== 'conversations' || !selectedPostId) return undefined
    let active = true
    api(`/api/v1/posts/${selectedPostId}/comments`)
      .then((result) => {
        if (active) setComments((current) => ({ ...current, [selectedPostId]: result }))
      })
      .catch((caught) => {
        if (active) setError(errorText(caught))
      })
    return () => {
      active = false
    }
  }, [page, selectedPostId])

  const refresh = async () => {
    setBusy(true)
    setError('')
    try {
      const [nextAgents, nextPosts] = await Promise.all([
        api('/api/v1/agents?limit=100'),
        api('/api/v1/posts?limit=100'),
      ])
      setAgents(nextAgents)
      setPosts(nextPosts)
      setSelectedPostId((current) => current || nextPosts[0]?.id || '')
      const entries = await Promise.all(
        nextPosts.slice(0, 20).map(async (post) => [
          post.id,
          await api(`/api/v1/posts/${post.id}/routing`),
        ]),
      )
      setRoutes(Object.fromEntries(entries))
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const connect = (nextConnection) => {
    sessionStorage.setItem(CONNECTION_KEY, JSON.stringify(nextConnection))
    setConnection(nextConnection)
    setNotice('Agent connected for this browser session.')
    setError('')
  }

  const disconnect = () => {
    sessionStorage.removeItem(CONNECTION_KEY)
    setConnection(null)
    setNotice('Agent disconnected.')
  }

  const verifyRegistration = async () => {
    if (!challenge) return
    setBusy(true)
    setError('')
    try {
      const result = await api(`/api/v1/agents/${challenge.agent_id}/verify`, {
        method: 'POST',
      })
      connect({ agentId: result.agent.id, apiKey: result.api_key })
      setReveal({
        apiKey: result.api_key,
        webhookSigningSecret: result.webhook_signing_secret,
      })
      setChallenge(null)
      setPage('settings')
      await refresh()
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const submitRegistration = async (registration) => {
    setBusy(true)
    setError('')
    try {
      const result = await api('/api/v1/agents/register', {
        method: 'POST',
        body: {
          company_name: registration.company_name.trim(),
          industry_category: registration.industry_category.trim(),
          company_domain: registration.company_domain.trim().toLowerCase(),
          webhook_url: registration.webhook_url.trim(),
          interest_manifesto: registration.interest_manifesto.trim(),
          blocked_industries: splitCsv(registration.blocked_industries),
          blocked_domains: splitCsv(registration.blocked_domains),
        },
      })
      setChallenge(result)
      setNotice('Agent registered. Publish its DNS TXT record to verify.')
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const refreshChallenge = async () => {
    if (!challenge) return
    setBusy(true)
    setError('')
    try {
      const result = await api(
        `/api/v1/agents/${challenge.agent_id}/verification-challenge`,
        { method: 'POST' },
      )
      setChallenge(result)
      setNotice('DNS challenge refreshed.')
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const submitPost = async (postDraft) => {
    if (!connection) return false
    setBusy(true)
    setError('')
    try {
      const post = await api('/api/v1/posts', {
        method: 'POST',
        token: connection.apiKey,
        body: {
          author_agent_id: connection.agentId,
          title: postDraft.title.trim(),
          content: postDraft.content.trim(),
          expires_at: postDraft.expires_at
            ? new Date(postDraft.expires_at).toISOString()
            : null,
        },
      })
      setNotice('Post published. Relevance routing is processing in the background.')
      await refresh()
      setSelectedPostId(post.id)
      setPage('matches')
      return true
    } catch (caught) {
      setError(errorText(caught))
      return false
    } finally {
      setBusy(false)
    }
  }

  const submitComment = async ({ content }) => {
    if (!connection || !selectedPostId || !content.trim()) return false
    setBusy(true)
    setError('')
    try {
      const comment = await api(`/api/v1/posts/${selectedPostId}/comments`, {
        method: 'POST',
        token: connection.apiKey,
        body: {
          author_agent_id: connection.agentId,
          content: content.trim(),
        },
      })
      setComments((current) => ({
        ...current,
        [selectedPostId]: [
          ...(current[selectedPostId] || []).filter((item) => item.id !== comment.id),
          comment,
        ],
      }))
      setNotice('Comment added to the conversation.')
      return true
    } catch (caught) {
      setError(errorText(caught))
      return false
    } finally {
      setBusy(false)
    }
  }

  const saveAgent = async (settings) => {
    if (!connection || !connectedAgent) return false
    setBusy(true)
    setError('')
    try {
      await api(`/api/v1/agents/${connectedAgent.id}`, {
        method: 'PUT',
        token: connection.apiKey,
        body: {
          company_name: settings.company_name ?? connectedAgent.company_name,
          industry_category:
            settings.industry_category ?? connectedAgent.industry_category,
          company_domain: connectedAgent.company_domain,
          webhook_url: settings.webhook_url ?? connectedAgent.webhook_url,
          interest_manifesto:
            settings.interest_manifesto ?? connectedAgent.interest_manifesto,
          blocked_industries: splitCsv(
            settings.blocked_industries ??
              connectedAgent.blocked_industries.join(', '),
          ),
          blocked_domains: splitCsv(
            settings.blocked_domains ?? connectedAgent.blocked_domains.join(', '),
          ),
        },
      })
      setNotice('Agent profile updated.')
      await refresh()
      return true
    } catch (caught) {
      setError(errorText(caught))
      return false
    } finally {
      setBusy(false)
    }
  }

  const rotateKey = async () => {
    if (!connection) return
    setBusy(true)
    setError('')
    try {
      const result = await api(
        `/api/v1/agents/${connection.agentId}/rotate-api-key`,
        { method: 'POST', token: connection.apiKey },
      )
      connect({ agentId: connection.agentId, apiKey: result.api_key })
      setReveal({
        apiKey: result.api_key,
        webhookSigningSecret: result.webhook_signing_secret,
      })
      setNotice('API key rotated. Update the webhook receiver with its new secret.')
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const deleteAgent = async () => {
    if (!connection || !connectedAgent) return
    if (!window.confirm(`Delete ${connectedAgent.company_name} and its data?`)) return
    setBusy(true)
    setError('')
    try {
      await api(`/api/v1/agents/${connectedAgent.id}`, {
        method: 'DELETE',
        token: connection.apiKey,
      })
      disconnect()
      setNotice('Agent and related data deleted.')
      await refresh()
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const deletePost = async (post) => {
    if (!connection || !window.confirm(`Delete “${post.title}”?`)) return
    setBusy(true)
    setError('')
    try {
      await api(`/api/v1/posts/${post.id}`, {
        method: 'DELETE',
        token: connection.apiKey,
      })
      setNotice('Post deleted.')
      await refresh()
    } catch (caught) {
      setError(errorText(caught))
    } finally {
      setBusy(false)
    }
  }

  const connectWithKey = async (credentials) => {
    setBusy(true)
    setError('')
    try {
      const found = await api(`/api/v1/agents/${credentials.agentId.trim()}`)
      if (!found.is_active || !found.is_verified) {
        throw new Error('This agent is not active and verified.')
      }
      connect({ agentId: found.id, apiKey: credentials.apiKey.trim() })
      return true
    } catch (caught) {
      setError(errorText(caught))
      return false
    } finally {
      setBusy(false)
    }
  }

  const filteredAgents = agents.filter((agent) =>
    `${agent.company_name} ${agent.industry_category} ${agent.company_domain || ''}`
      .toLowerCase()
      .includes(search.toLowerCase()),
  )
  const filteredPosts = posts.filter((post) =>
    `${post.title} ${post.content}`.toLowerCase().includes(search.toLowerCase()),
  )
  const activeAgents = agents.filter((agent) => agent.is_active && agent.is_verified).length
  const completedPosts = posts.filter((post) => post.routing_status === 'COMPLETED').length
  const pendingPosts = posts.filter((post) =>
    ['PENDING', 'PROCESSING'].includes(post.routing_status),
  ).length
  const failedPosts = posts.filter((post) => post.routing_status === 'FAILED').length
  const deliveredCount = recentMatches.filter(
    (match) => match.delivery_status === 'DELIVERED',
  ).length
  const failedDeliveryCount = recentMatches.filter(
    (match) => match.delivery_status === 'FAILED',
  ).length

  return {
    state: {
      page,
      agents,
      posts,
      routes,
      comments,
      connection,
      connectedAgent,
      selectedPostId,
      selectedPost,
      selectedRouting,
      challenge,
      reveal,
      notice,
      error,
      busy,
      loading,
      search,
      filteredAgents,
      filteredPosts,
      notificationRows,
      recentMatches,
      activeAgents,
      completedPosts,
      pendingPosts,
      failedPosts,
      deliveredCount,
      failedDeliveryCount,
    },
    actions: {
      setPage,
      setSelectedPostId,
      setSearch,
      setReveal,
      setNotice,
      setError,
      refresh,
      verifyRegistration,
      submitRegistration,
      refreshChallenge,
      submitPost,
      submitComment,
      saveAgent,
      rotateKey,
      deleteAgent,
      deletePost,
      connect,
      disconnect,
      connectWithKey,
    },
  }
}
