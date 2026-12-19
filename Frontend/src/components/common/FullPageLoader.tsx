import BrandMark from '@/components/common/BrandMark'

export default function FullPageLoader({ message = 'Preparing your workspace…' }: { message?: string }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-ivory text-espresso">
      <BrandMark className="animate-pulse" />
      <p className="text-sm text-muted">{message}</p>
    </div>
  )
}
