import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('VerityHire UI error boundary caught:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-ivory px-6 py-12 text-espresso">
          <div className="editorial-panel max-w-md rounded-3xl p-8 text-center">
            <p className="font-accent text-xl text-terracotta">Pardon the interruption</p>
            <h1 className="mt-1 font-display text-3xl font-semibold">Something went awry</h1>
            <p className="mt-3 text-sm text-muted">
              An unexpected display error occurred. Refresh the page to continue where you left off.
            </p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="mt-6 rounded-full bg-terracotta px-6 py-2.5 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
            >
              Reload Page
            </button>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
