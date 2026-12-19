import { FileText, UploadCloud, X } from 'lucide-react'
import { useRef, useState, type DragEvent } from 'react'
import { cn } from '@/lib/utils'

interface FileDropzoneProps {
  label: string
  hint?: string
  multiple?: boolean
  maxSizeMB?: number
  files: File[]
  onFilesChange: (files: File[]) => void
  onValidationError?: (message: string) => void
  tone?: 'terracotta' | 'teal'
}

export default function FileDropzone({
  label,
  hint = 'PDF or DOCX · up to 10 MB per file',
  multiple = false,
  maxSizeMB = 10,
  files,
  onFilesChange,
  onValidationError,
  tone = 'terracotta',
}: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [dragging, setDragging] = useState(false)

  const validateAndAdd = (incoming: FileList | null) => {
    if (!incoming || incoming.length === 0) return
    const valid: File[] = []
    const maxBytes = maxSizeMB * 1024 * 1024
    for (const file of Array.from(incoming)) {
      const ext = file.name.toLowerCase().split('.').pop() ?? ''
      if (!['pdf', 'docx'].includes(ext)) {
        onValidationError?.(`"${file.name}" is not a supported format. Upload PDF or DOCX only.`)
        continue
      }
      if (file.size > maxBytes) {
        onValidationError?.(`"${file.name}" exceeds the ${maxSizeMB} MB size limit.`)
        continue
      }
      valid.push(file)
    }
    if (valid.length === 0) return
    if (multiple) {
      const merged = [...files]
      for (const f of valid) {
        if (!merged.some((e) => e.name === f.name && e.size === f.size)) {
          merged.push(f)
        }
      }
      onFilesChange(merged)
    } else {
      onFilesChange([valid[0]])
    }
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setDragging(false)
    validateAndAdd(e.dataTransfer.files)
  }

  const borderActive = tone === 'teal' ? 'border-teal bg-teal/5' : 'border-terracotta bg-terracotta/5'
  const iconTone = tone === 'teal' ? 'text-teal' : 'text-terracotta'

  return (
    <div className="space-y-3">
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          'flex cursor-pointer flex-col items-center justify-center rounded-3xl border-2 border-dashed px-6 py-8 text-center transition',
          dragging ? borderActive : 'border-border bg-ivory/60 hover:border-espresso/40 hover:bg-beige/30',
        )}
      >
        <UploadCloud className={cn('h-8 w-8', iconTone)} />
        <p className="mt-3 text-sm font-semibold text-espresso">{label}</p>
        <p className="mt-1 text-xs text-muted">{hint}</p>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          multiple={multiple}
          data-testid="resume-file-input"
          className="hidden"
          onChange={(e) => {
            validateAndAdd(e.target.files)
            e.target.value = ''
          }}
        />
      </div>

      {files.length > 0 && (
        <ul className="space-y-2">
          {files.map((file, idx) => (
            <li
              key={`${file.name}-${idx}`}
              className="flex items-center justify-between gap-3 rounded-2xl border border-border bg-cream px-4 py-2.5 text-sm"
            >
              <div className="flex min-w-0 items-center gap-2.5">
                <FileText className={cn('h-4 w-4 shrink-0', iconTone)} />
                <span className="truncate font-medium text-espresso">{file.name}</span>
                <span className="shrink-0 text-xs text-muted">
                  {(file.size / 1024).toFixed(1)} KB
                </span>
              </div>
              <button
                type="button"
                aria-label={`Remove ${file.name}`}
                onClick={() => onFilesChange(files.filter((_, i) => i !== idx))}
                className="cursor-pointer rounded-full p-1 text-muted transition hover:bg-beige/60 hover:text-espresso"
              >
                <X className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
