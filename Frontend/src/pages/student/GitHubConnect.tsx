import { AlertCircle, ExternalLink, GitBranch, RefreshCw, Unlink } from 'lucide-react'
import { useEffect, useState } from 'react'
import FullPageLoader from '@/components/common/FullPageLoader'
import EditorialButton from '@/components/ui/EditorialButton'
import EditorialInput from '@/components/ui/EditorialInput'
import { extractApiErrorMessage } from '@/services/api/client'
import { phaseCService } from '@/services/student/phaseCService'
import type { GitHubAccountInfo, VerifiedRepositoryItem } from '@/types/phaseC'

export default function GitHubConnect() {
  const [account, setAccount] = useState<GitHubAccountInfo | null>(null)
  const [repos, setRepos] = useState<VerifiedRepositoryItem[]>([])
  const [repoUrl, setRepoUrl] = useState('')
  const [shareWithHr, setShareWithHr] = useState(false)
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadData = async () => {
    const [acc, list] = await Promise.all([
      phaseCService.getGitHubAccount(),
      phaseCService.listRepositories(),
    ])
    setAccount(acc)
    setRepos(list)
  }

  useEffect(() => {
    loadData().finally(() => setLoading(false))
  }, [])

  const handleOAuthConnect = async () => {
    setError(null)
    setMessage(null)
    try {
      const resp = await phaseCService.getGitHubConnect()
      if (resp.configured && resp.authorization_url) {
        window.location.href = resp.authorization_url
      } else {
        setMessage(resp.message ?? 'GitHub OAuth is not configured yet. Use manual public repo URL analysis below.')
      }
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not start GitHub connection.'))
    }
  }

  const handleAnalyze = async () => {
    setError(null)
    setMessage(null)
    if (!repoUrl.trim().startsWith('https://github.com/')) {
      setError('Enter a valid https://github.com/<owner>/<repo> URL.')
      return
    }
    setAnalyzing(true)
    try {
      const saved = await phaseCService.analyzeRepository(repoUrl.trim(), shareWithHr)
      setRepos((prev) => [saved, ...prev.filter((r) => r.id !== saved.id)])
      setRepoUrl('')
      setMessage(`Analyzed ${saved.repository_name} read-only (no code executed).`)
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Repository analysis failed.'))
    } finally {
      setAnalyzing(false)
    }
  }

  const handleToggleShare = async (repo: VerifiedRepositoryItem) => {
    const updated = await phaseCService.toggleRepoShare(repo.id, !repo.shared_with_hr)
    setRepos((prev) => prev.map((r) => (r.id === updated.id ? updated : r)))
  }

  const handleDisconnect = async () => {
    await phaseCService.disconnectGitHub()
    await loadData()
    setMessage('GitHub account disconnected and encrypted token deleted.')
  }

  if (loading) return <FullPageLoader message="Loading GitHub evidence…" />

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-accent text-2xl text-terracotta">Code Provenance</p>
          <h1 className="font-display text-3xl font-semibold text-espresso">GitHub Evidence</h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            Inspect public repository metadata, READMEs, and dependency manifests read-only.
            VerityHire never downloads or executes repository code.
          </p>
        </div>
        {account?.connected ? (
          <button
            type="button"
            onClick={handleDisconnect}
            className="inline-flex cursor-pointer items-center gap-2 rounded-full border border-border bg-cream px-4 py-2 text-xs font-semibold text-espresso"
          >
            <Unlink className="h-3.5 w-3.5" />
            Disconnect @{account.account?.github_username}
          </button>
        ) : (
          <EditorialButton variant="teal" onClick={handleOAuthConnect}>
            <GitBranch className="h-4 w-4" />
            Connect GitHub Account
          </EditorialButton>
        )}
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-2xl border border-danger/30 bg-danger/5 px-4 py-3 text-sm text-danger">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {message && (
        <div role="status" className="rounded-2xl border border-teal/30 bg-teal/5 px-4 py-3 text-sm text-teal">
          {message}
        </div>
      )}

      <section className="editorial-panel rounded-3xl p-6">
        <h2 className="font-heading text-xl text-espresso">Analyze Public Repository URL</h2>
        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <EditorialInput
              label="GitHub Repository URL"
              placeholder="https://github.com/owner/repository"
              value={repoUrl}
              onChange={(e) => setRepoUrl(e.target.value)}
            />
          </div>
          <EditorialButton
            variant="terracotta"
            isLoading={analyzing}
            loadingText="Inspecting…"
            onClick={handleAnalyze}
          >
            <RefreshCw className="h-4 w-4" />
            Analyze Repo
          </EditorialButton>
        </div>
        <label className="mt-3 inline-flex cursor-pointer items-center gap-2 text-xs text-muted">
          <input
            type="checkbox"
            checked={shareWithHr}
            onChange={(e) => setShareWithHr(e.target.checked)}
            className="h-4 w-4 accent-teal"
          />
          Share this repository evidence with HR recruiters when matched by email
        </label>
      </section>

      <div className="grid gap-4 md:grid-cols-2">
        {repos.map((repo) => (
          <article key={repo.id} className="editorial-card rounded-3xl p-6">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="font-heading text-xl text-espresso">{repo.repository_name}</h3>
                <p className="text-xs text-muted">
                  {repo.primary_language ?? 'Multi-language'} · {repo.verification_status.replace(/_/g, ' ')}
                </p>
              </div>
              <a href={repo.repository_url} target="_blank" rel="noreferrer" className="text-teal">
                <ExternalLink className="h-4 w-4" />
              </a>
            </div>
            {repo.description && <p className="mt-2 text-sm text-espresso">{repo.description}</p>}
            {repo.readme_summary && (
              <p className="mt-2 rounded-xl bg-ivory/80 p-3 text-xs text-muted">
                {repo.readme_summary}
              </p>
            )}
            <div className="mt-3 flex flex-wrap gap-1.5">
              {repo.detected_technologies.map((tech) => (
                <span key={tech} className="rounded-full bg-teal/10 px-2.5 py-0.5 text-[11px] font-semibold text-teal">
                  {tech}
                </span>
              ))}
            </div>
            <div className="mt-4 flex items-center justify-between border-t border-border/70 pt-3 text-xs">
              <span className="text-muted">
                Checked {new Date(repo.last_checked_at).toLocaleDateString()}
              </span>
              <button
                type="button"
                onClick={() => handleToggleShare(repo)}
                className="cursor-pointer font-semibold text-terracotta hover:underline"
              >
                {repo.shared_with_hr ? 'Shared with HR (click to hide)' : 'Private (share with HR)'}
              </button>
            </div>
          </article>
        ))}
        {repos.length === 0 && (
          <p className="text-sm text-muted">No repositories analyzed yet.</p>
        )}
      </div>
    </div>
  )
}
