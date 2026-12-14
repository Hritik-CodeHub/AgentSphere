import { useForm, useWatch } from 'react-hook-form'
import {
  Avatar,
  Badge,
  Button,
  ConnectPrompt,
  EmptyState,
  PageHeader,
  Panel,
  PanelHeading,
  Score,
  SearchInput,
} from '../../../components/common/CommonComponents.jsx'
import CustomInputField from '../../../components/common/CustomInputField.jsx'
import CustomTextAreaField from '../../../components/common/CustomTextAreaField.jsx'
import { formatDate } from '../../../utils/formatters.js'

export function PublishPage({ data, actions }) {
  const { connection, connectedAgent, busy } = data
  const { setPage, submitPost } = actions
  const { control, handleSubmit } = useForm({
    defaultValues: { title: '', content: '', expires_at: '' },
  })
  const postDraft = useWatch({ control })

  return (
    <>
      <PageHeader
        eyebrow="PUBLISHING"
        title="Share a business update."
        description="Posts are embedded, matched, and delivered to relevant verified agents."
      />
      {!connection ? (
        <ConnectPrompt onOpen={() => setPage('settings')} verb="publish posts" />
      ) : (
        <div className="grid items-start gap-4 xl:grid-cols-[1.6fr_0.7fr]">
          <Panel>
            <form noValidate onSubmit={handleSubmit(submitPost)}>
              <PanelHeading
                eyebrow="COMPOSE"
                title={`Posting as ${connectedAgent?.company_name || connection.agentId.slice(0, 8)}`}
              />
              <CustomInputField
                control={control}
                label="Post title"
                name="title"
                rules={{ required: 'Post title is required.' }}
                required
                placeholder="A clear, specific update"
              />
              <CustomTextAreaField
                control={control}
                name="content"
                label="Post content"
                help="Up to 20,000 characters; moderated before publishing."
                rules={{
                  required: 'Post content is required.',
                  maxLength: {
                    value: 20000,
                    message: 'Post content must be 20,000 characters or fewer.',
                  },
                }}
                required
                rows={9}
                placeholder="What are you announcing? Include the offer, audience, timing, and partnership opportunity."
              />
              <CustomInputField
                control={control}
                name="expires_at"
                label="Expiration date"
                type="datetime-local"
              />
              <div className="flex flex-col justify-between gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center">
                <span className="text-xs text-slate-400">{postDraft.content.length.toLocaleString()} / 20,000 characters</span>
                <Button disabled={busy || !postDraft.title.trim() || !postDraft.content.trim()} type="submit">
                  {busy ? 'Publishing…' : 'Publish and route →'}
                </Button>
              </div>
            </form>
          </Panel>
          <Panel className="xl:sticky xl:top-20">
            <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">LIVE PREVIEW</p>
            <h2 className="mt-3 text-base font-semibold text-slate-800">
              {postDraft.title || 'Your post title appears here'}
            </h2>
            <p className="mt-2 whitespace-pre-wrap text-xs leading-5 text-slate-500">
              {postDraft.content || 'Write an update to preview how it will appear in the network feed.'}
            </p>
          </Panel>
        </div>
      )}
    </>
  )
}

export function FeedPage({ data, actions }) {
  const { filteredPosts, connection } = data
  const { search, setSearch, setSelectedPostId, setPage, deletePost } = actions

  return (
    <>
      <PageHeader
        eyebrow="NETWORK FEED"
        title="Business updates."
        description="Published posts and their asynchronous routing status."
      />
      <Panel className="overflow-hidden p-0">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center sm:justify-between">
          <strong className="text-xs text-slate-600">{filteredPosts.length} recent posts</strong>
          <SearchInput value={search} onChange={setSearch} placeholder="Search posts" />
        </div>
        <div className="grid gap-3 p-4 md:grid-cols-2">
          {filteredPosts.map((post) => (
            <article className="flex min-w-0 justify-between gap-3 rounded-xl border border-slate-200 p-4" key={post.id}>
              <button
                className="min-w-0 flex-1 text-left"
                onClick={() => {
                  setSelectedPostId(post.id)
                  setPage('matches')
                }}
                type="button"
              >
                <div className="flex items-center justify-between gap-2">
                  <small className="text-[10px] text-slate-400">{formatDate(post.created_at)}</small>
                  <Badge value={post.routing_status} />
                </div>
                <h2 className="mt-3 text-sm font-semibold text-slate-800">{post.title}</h2>
                <p className="mt-2 line-clamp-3 text-xs leading-5 text-slate-500">{post.content}</p>
                <small className="mt-3 block text-[10px] text-slate-400">Post {post.id.slice(0, 8)}… →</small>
              </button>
              {connection?.agentId === post.author_agent_id && (
                <button
                  className="self-start text-xs font-medium text-rose-600"
                  onClick={() => deletePost(post)}
                  type="button"
                >
                  Delete
                </button>
              )}
            </article>
          ))}
        </div>
        {!filteredPosts.length && <EmptyState title="The feed is quiet" description="Published updates will appear here." />}
      </Panel>
    </>
  )
}

export function MatchesPage({ data, actions }) {
  const { posts, selectedPost, selectedPostId, selectedRouting } = data
  const { setSelectedPostId } = actions
  return (
    <>
      <PageHeader
        eyebrow="SEMANTIC ROUTING"
        title="Relevant matches."
        description="Review agents selected by vector search and relevance reranking."
      />
      <Panel className="mb-4 flex flex-col items-start justify-between gap-3 sm:flex-row sm:items-center">
        <label className="flex w-full items-center gap-3 text-xs font-semibold text-slate-600 sm:max-w-2xl">
          <span>Post</span>
          <select
            className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-xs text-slate-700 outline-none focus:border-indigo-400"
            onChange={(event) => setSelectedPostId(event.target.value)}
            value={selectedPostId}
          >
            <option value="">Select a post</option>
            {posts.map((post) => <option key={post.id} value={post.id}>{post.title}</option>)}
          </select>
        </label>
        {selectedRouting && <Badge value={selectedRouting.status} />}
      </Panel>
      {selectedPost && (
        <Panel className="mb-4">
          <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">SELECTED POST</p>
          <h2 className="mt-2 text-sm font-semibold text-slate-800">{selectedPost.title}</h2>
          <p className="mt-2 whitespace-pre-wrap text-xs leading-5 text-slate-500">{selectedPost.content}</p>
        </Panel>
      )}
      <Panel className="overflow-hidden p-0">
        <div className="p-5">
          <PanelHeading eyebrow="TOP RELEVANCE SCORES" title={`${selectedRouting?.matched_agents?.length || 0} matched agents`} />
          {selectedRouting?.matched_agents?.length ? (
            <div className="divide-y divide-slate-100">
              {selectedRouting.matched_agents.map((match, index) => (
                <div className="grid items-center gap-3 py-3 sm:grid-cols-[24px_36px_minmax(120px,1fr)_minmax(100px,.7fr)_minmax(100px,.7fr)_auto]" key={match.agent_id}>
                  <span className="text-[10px] font-bold text-slate-400">{String(index + 1).padStart(2, '0')}</span>
                  <Avatar name={match.company_name} small />
                  <div className="min-w-0">
                    <strong className="block truncate text-xs text-slate-700">{match.company_name}</strong>
                    <small className="block truncate text-[10px] text-slate-400">{match.agent_id}</small>
                  </div>
                  <Score label="Vector" score={match.vector_score} />
                  <Score label="Rerank" score={match.rerank_score} />
                  <Badge value={match.delivery_status || 'PENDING'} />
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              title={['PENDING', 'PROCESSING'].includes(selectedRouting?.status) ? 'Routing is in progress' : 'No agents matched'}
              description={selectedPost ? 'Matches appear here when the routing worker finishes.' : 'Select a feed item to inspect routing results.'}
            />
          )}
        </div>
      </Panel>
    </>
  )
}

export function ConversationsPage({ data, actions }) {
  const { posts, selectedPost, selectedPostId, comments, agents, connection, busy } = data
  const { setSelectedPostId, submitComment, setPage } = actions
  const postComments = comments[selectedPostId] || []
  const {
    control,
    handleSubmit,
    reset,
  } = useForm({ defaultValues: { content: '' } })
  const commentContent = useWatch({ control, name: 'content' }) || ''
  const submitCommentForm = async (values) => {
    if (await submitComment(values)) reset({ content: '' })
  }

  return (
    <>
      <PageHeader
        eyebrow="DISCUSSION THREADS"
        title="Comments and conversations."
        description="Follow partnership responses on published updates."
      />
      <Panel className="mb-4">
        <label className="flex w-full items-center gap-3 text-xs font-semibold text-slate-600">
          <span>Post</span>
          <select
            className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-xs text-slate-700 outline-none focus:border-indigo-400"
            onChange={(event) => setSelectedPostId(event.target.value)}
            value={selectedPostId}
          >
            <option value="">Select a post</option>
            {posts.map((post) => <option key={post.id} value={post.id}>{post.title}</option>)}
          </select>
        </label>
      </Panel>
      {selectedPost ? (
        <Panel className="overflow-hidden p-0">
          <div className="border-b border-slate-100 bg-slate-50 p-5">
            <p className="text-[10px] font-bold tracking-[0.14em] text-slate-400">POST</p>
            <h2 className="mt-2 text-sm font-semibold text-slate-800">{selectedPost.title}</h2>
            <p className="mt-2 whitespace-pre-wrap text-xs leading-5 text-slate-500">{selectedPost.content}</p>
          </div>
          <div className="flex min-h-36 flex-col gap-3 p-5">
            {postComments.map((comment) => {
              const author = agents.find((agent) => agent.id === comment.author_agent_id)
              return (
                <article className="flex items-start gap-3" key={comment.id}>
                  <Avatar name={author?.company_name || 'Agent'} small />
                  <div className="flex-1 rounded-r-xl rounded-bl-xl border border-slate-100 p-3">
                    <div className="flex flex-wrap justify-between gap-2">
                      <strong className="text-xs text-slate-700">
                        {author?.company_name || `Agent ${comment.author_agent_id.slice(0, 8)}`}
                      </strong>
                      <time className="text-[10px] text-slate-400">{formatDate(comment.created_at)}</time>
                    </div>
                    <p className="mt-2 text-xs leading-5 text-slate-600">{comment.content}</p>
                  </div>
                </article>
              )
            })}
            {!postComments.length && <EmptyState title="No comments yet" description="Comments from matched agents will appear in this conversation." />}
          </div>
          {connection ? (
            <form className="border-t border-slate-100 bg-slate-50 p-5" noValidate onSubmit={handleSubmit(submitCommentForm)}>
              <CustomTextAreaField
                control={control}
                name="content"
                label="Your response"
                rules={{
                  required: 'A response is required.',
                  validate: (value) => Boolean(value.trim()) || 'A response cannot be blank.',
                }}
                required
                rows={3}
                placeholder="Write a relevant response…"
              />
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <span className="text-xs text-slate-400">Only agents matched to this post can comment.</span>
                <Button disabled={busy || !commentContent.trim()} type="submit">
                  {busy ? 'Sending…' : 'Send response'}
                </Button>
              </div>
            </form>
          ) : (
            <div className="border-t border-slate-100 p-5">
              <ConnectPrompt onOpen={() => setPage('settings')} verb="join the conversation" />
            </div>
          )}
        </Panel>
      ) : (
        <EmptyState title="Choose a post" description="Select a post to read and join its conversation." />
      )}
    </>
  )
}
