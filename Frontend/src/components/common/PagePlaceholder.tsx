interface PagePlaceholderProps {
  title: string
  portal: 'Public' | 'Auth' | 'Student Portal' | 'HR Portal'
  description: string
}

export default function PagePlaceholder({ title, portal, description }: PagePlaceholderProps) {
  const accent = portal === 'HR Portal' ? 'text-teal' : 'text-terracotta'

  return (
    <section className="editorial-card animate-fade-in rounded-3xl p-8">
      <p className={`text-xs font-semibold uppercase tracking-[0.16em] ${accent}`}>{portal}</p>
      <h1 className="mt-2 font-display text-3xl font-semibold text-espresso">{title}</h1>
      <p className="mt-2 max-w-2xl text-sm leading-relaxed text-muted">{description}</p>
      <p className="mt-4 inline-block rounded-full bg-beige/70 px-3 py-1 text-xs font-medium text-espresso">
        Phase A complete — feature module scheduled for upcoming phase.
      </p>
    </section>
  )
}
