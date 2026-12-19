import { CheckCircle2, Clock, Mail, MapPin, MessageSquare, Send } from 'lucide-react'
import { type FormEvent, useState } from 'react'

export default function ContactPage() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [topic, setTopic] = useState('general')
  const [message, setMessage] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!name.trim() || !email.trim() || !email.includes('@') || message.trim().length < 10) {
      setError('Please enter your name, a valid email address, and a brief message (10+ characters).')
      return
    }
    setSubmitted(true)
  }

  return (
    <div className="animate-fade-in space-y-12">
      <section className="editorial-panel rounded-[2.25rem] p-9 sm:p-12">
        <p className="font-accent text-2xl text-terracotta">Get in touch</p>
        <h1 className="mt-2 font-display text-4xl font-semibold text-espresso sm:text-5xl">
          We&apos;d love to hear from you.
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-relaxed text-muted">
          Questions about onboarding your university, bringing VerityHire to your hiring team, or
          getting help with your account? Send us a note and our team will respond promptly.
        </p>
      </section>

      <div className="grid gap-8 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <div className="editorial-card rounded-3xl p-6">
            <div className="flex items-start gap-3">
              <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-terracotta/10 text-terracotta">
                <Mail className="h-5 w-5" />
              </span>
              <div>
                <h2 className="font-heading text-lg text-espresso">General &amp; Support</h2>
                <p className="mt-1 text-sm text-muted">hello@verityhire.com</p>
                <p className="text-xs text-muted">For account help, feedback, and platform inquiries</p>
              </div>
            </div>
          </div>

          <div className="editorial-card rounded-3xl p-6">
            <div className="flex items-start gap-3">
              <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-teal/10 text-teal">
                <MessageSquare className="h-5 w-5" />
              </span>
              <div>
                <h2 className="font-heading text-lg text-espresso">Partnerships &amp; Campuses</h2>
                <p className="mt-1 text-sm text-muted">partners@verityhire.com</p>
                <p className="text-xs text-muted">For universities, placement cells, and recruiting teams</p>
              </div>
            </div>
          </div>

          <div className="editorial-card rounded-3xl p-6">
            <div className="flex items-start gap-3">
              <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-beige/70 text-espresso">
                <Clock className="h-5 w-5" />
              </span>
              <div>
                <h2 className="font-heading text-lg text-espresso">Response Hours</h2>
                <p className="mt-1 text-sm text-muted">Monday – Friday · 9:30 AM – 6:30 PM IST</p>
                <p className="mt-1 inline-flex items-center gap-1 text-xs text-muted">
                  <MapPin className="h-3.5 w-3.5" />
                  Remote-first team supporting learners and employers globally
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="editorial-card rounded-[2rem] p-7 sm:p-9 lg:col-span-7">
          {submitted ? (
            <div className="py-10 text-center">
              <CheckCircle2 className="mx-auto h-10 w-10 text-teal" />
              <h2 className="mt-4 font-display text-3xl font-semibold text-espresso">
                Message prepared
              </h2>
              <p className="mx-auto mt-2 max-w-md text-sm text-muted">
                Thank you, <strong>{name}</strong>. For urgent requests while email dispatch is being
                configured, you can also reach us directly at{' '}
                <a href="mailto:hello@verityhire.com" className="font-semibold text-teal hover:underline">
                  hello@verityhire.com
                </a>
                .
              </p>
              <button
                type="button"
                onClick={() => {
                  setSubmitted(false)
                  setName('')
                  setEmail('')
                  setMessage('')
                }}
                className="mt-6 cursor-pointer rounded-full border border-border bg-cream px-6 py-2 text-xs font-semibold text-espresso hover:bg-beige/60"
              >
                Send another message
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              <h2 className="font-heading text-2xl text-espresso">Send a message</h2>
              {error && (
                <p role="alert" className="rounded-xl border border-danger/30 bg-danger/5 px-4 py-2.5 text-sm text-danger">
                  {error}
                </p>
              )}
              <div className="grid gap-4 sm:grid-cols-2">
                <label className="block space-y-1.5 text-sm">
                  <span className="font-medium text-espresso">Full Name *</span>
                  <input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Your name"
                    className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
                  />
                </label>
                <label className="block space-y-1.5 text-sm">
                  <span className="font-medium text-espresso">Email Address *</span>
                  <input
                    required
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@domain.com"
                    className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
                  />
                </label>
              </div>

              <label className="block space-y-1.5 text-sm">
                <span className="font-medium text-espresso">Topic</span>
                <select
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  className="w-full rounded-xl border border-border bg-cream px-3.5 py-2.5 text-sm"
                >
                  <option value="general">General Inquiry</option>
                  <option value="student">Student Support</option>
                  <option value="hr">HR / Employer Demo</option>
                  <option value="campus">University Partnership</option>
                </select>
              </label>

              <label className="block space-y-1.5 text-sm">
                <span className="font-medium text-espresso">Message *</span>
                <textarea
                  required
                  rows={5}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Tell us how we can help…"
                  className="w-full rounded-xl border border-border bg-ivory/60 px-3.5 py-2.5 text-sm"
                />
              </label>

              <button
                type="submit"
                className="inline-flex cursor-pointer items-center gap-2 rounded-full bg-terracotta px-7 py-3 text-sm font-semibold text-cream transition hover:bg-terracotta-dark"
              >
                <Send className="h-4 w-4" />
                Send Message
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
