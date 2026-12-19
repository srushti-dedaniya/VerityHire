interface ScoreRingProps {
  value: number
  label: string
  sublabel?: string
  tone?: 'terracotta' | 'teal' | 'espresso'
  size?: number
}

export default function ScoreRing({
  value,
  label,
  sublabel,
  tone = 'terracotta',
  size = 116,
}: ScoreRingProps) {
  const clamped = Math.max(0, Math.min(100, value))
  const strokeWidth = 9
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const dashOffset = circumference - (clamped / 100) * circumference

  const strokeColor =
    tone === 'teal' ? '#174D49' : tone === 'espresso' ? '#29251F' : '#A95635'

  return (
    <div className="flex flex-col items-center text-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90" aria-label={`${label}: ${clamped.toFixed(1)}%`}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#E5D5C1"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-display text-2xl font-semibold text-espresso">
            {clamped.toFixed(0)}
            <span className="text-sm font-normal text-muted">%</span>
          </span>
        </div>
      </div>
      <p className="mt-2.5 text-sm font-semibold text-espresso">{label}</p>
      {sublabel && <p className="mt-0.5 text-[11px] text-muted">{sublabel}</p>}
    </div>
  )
}
