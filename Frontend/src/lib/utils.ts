import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

/** Merge Tailwind CSS class names safely (compatible with shadcn/ui components). */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
