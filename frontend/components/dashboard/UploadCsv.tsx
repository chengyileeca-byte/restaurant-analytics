'use client'

import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { cn } from '@/lib/utils'
import { uploadSalesCsv } from '@/lib/api'
import type { UploadResult } from '@/types/api'
import { useRef, useState } from 'react'

interface Props {
  onSuccess: () => void   // parent calls this to re-fetch KPIs
}

type UploadState = 'idle' | 'uploading' | 'success' | 'error'

export function UploadCsv({ onSuccess }: Props) {
  const [open,     setOpen]    = useState(false)
  const [state,    setState]   = useState<UploadState>('idle')
  const [result,   setResult]  = useState<UploadResult | null>(null)
  const [errMsg,   setErrMsg]  = useState<string>('')
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  function reset() {
    setState('idle')
    setResult(null)
    setErrMsg('')
  }

  async function handleFile(file: File) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setErrMsg('Please select a .csv file')
      setState('error')
      return
    }
    setState('uploading')
    try {
      const res = await uploadSalesCsv(file)
      setResult(res)
      setState('success')
      onSuccess()
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : 'Upload failed')
      setState('error')
    }
  }

  function onDrop(e: React.DragEvent) {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  function onInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (file) handleFile(file)
  }

  return (
    <Dialog open={open} onOpenChange={v => { setOpen(v); if (!v) reset() }}>
      <DialogTrigger className={cn(buttonVariants({ variant: 'outline', size: 'sm' }))}>
        Upload Sales Data
      </DialogTrigger>

      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Upload POS Sales CSV</DialogTitle>
        </DialogHeader>

        {/* Idle / uploading — show drop zone */}
        {(state === 'idle' || state === 'uploading') && (
          <div
            className={`mt-2 flex flex-col items-center justify-center gap-3 rounded-xl border-2 border-dashed p-10 transition-colors cursor-pointer
              ${dragging ? 'border-primary bg-primary/5' : 'border-border hover:border-primary/50'}`}
            onDragOver={e => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".csv"
              className="hidden"
              onChange={onInputChange}
            />
            {state === 'uploading' ? (
              <>
                <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
                <p className="text-sm text-muted-foreground">Uploading and processing...</p>
              </>
            ) : (
              <>
                <svg className="h-10 w-10 text-muted-foreground" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                    d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                </svg>
                <p className="text-sm font-medium">Drag & drop CSV here, or click to select</p>
                <p className="text-xs text-muted-foreground">Supports Square POS Item Sales Report</p>
              </>
            )}
          </div>
        )}

        {/* Success state */}
        {state === 'success' && result && (
          <div className="mt-2 space-y-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 dark:border-emerald-800 dark:bg-emerald-950">
            <div className="flex items-center gap-2">
              <svg className="h-5 w-5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              <span className="font-semibold text-emerald-700 dark:text-emerald-400">Upload Successful</span>
            </div>
            <div className="grid grid-cols-3 gap-3 text-center text-sm">
              <div>
                <p className="text-2xl font-bold">{result.rows_uploaded.toLocaleString()}</p>
                <p className="text-muted-foreground text-xs">Rows Written</p>
              </div>
              <div>
                <p className="text-2xl font-bold">{result.rows_skipped.toLocaleString()}</p>
                <p className="text-muted-foreground text-xs">Skipped (duplicates)</p>
              </div>
              <div>
                <p className="text-2xl font-bold">{result.duration_ms.toFixed(0)}</p>
                <p className="text-muted-foreground text-xs">ms</p>
              </div>
            </div>
            {result.errors.length > 0 && (
              <Badge variant="outline" className="border-amber-400 text-amber-600">
                {result.errors.length} validation errors
              </Badge>
            )}
            <Button className="w-full" onClick={() => setOpen(false)}>Close</Button>
          </div>
        )}

        {/* Error state */}
        {state === 'error' && (
          <div className="mt-2 space-y-3 rounded-xl border border-red-200 bg-red-50 p-4 dark:border-red-800 dark:bg-red-950">
            <div className="flex items-center gap-2">
              <svg className="h-5 w-5 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
              <span className="font-semibold text-red-700 dark:text-red-400">Upload Failed</span>
            </div>
            <p className="text-sm text-muted-foreground break-all">{errMsg}</p>
            <Button variant="outline" className="w-full" onClick={reset}>Retry</Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  )
}
