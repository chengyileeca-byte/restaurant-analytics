'use client'

import { Skeleton } from '@/components/ui/skeleton'
import type { HeatmapData } from '@/types/api'
import { useState } from 'react'
import React from 'react'

interface Props {
  data:    HeatmapData | null
  loading: boolean
}

interface TooltipState {
  day:   string
  hour:  number
  count: number
  x:     number
  y:     number
}

function cellColor(value: number, maxValue: number): string {
  if (maxValue === 0 || value === 0) return 'hsl(220, 14%, 96%)'
  const intensity = value / maxValue          // 0…1
  const lightness = 95 - intensity * 58       // 95% (empty) → 37% (peak)
  return `hsl(25, 90%, ${lightness}%)`        // warm amber/orange ramp
}

export function OpsHeatmap({ data, loading }: Props) {
  const [tooltip, setTooltip] = useState<TooltipState | null>(null)

  if (loading) return <Skeleton className="h-[520px] w-full rounded-xl" />
  if (!data) return (
    <div className="flex h-[520px] items-center justify-center text-muted-foreground">
      No data
    </div>
  )

  const { matrix, hours, days, max_value } = data

  return (
    <div className="relative overflow-x-auto">
      {/* Colour scale legend */}
      <div className="mb-3 flex items-center gap-2 text-xs text-muted-foreground">
        <span>Low</span>
        {[0, 0.2, 0.4, 0.6, 0.8, 1].map(p => (
          <span
            key={p}
            className="inline-block h-3 w-6 rounded-sm"
            style={{ backgroundColor: cellColor(p * max_value, max_value) }}
          />
        ))}
        <span>High</span>
      </div>

      <div
        className="grid text-xs select-none"
        style={{ gridTemplateColumns: `3rem repeat(${days.length}, 1fr)` }}
      >
        {/* Header row: day labels */}
        <div />
        {days.map(d => (
          <div key={d} className="py-1 text-center font-medium text-muted-foreground">
            {d}
          </div>
        ))}

{/* Data rows: one per hour */}
        {hours.map(hour => (
          <React.Fragment key={`hour-row-${hour}`}>
            {/* Hour label */}
            <div
              className="flex items-center justify-end pr-2 font-mono text-muted-foreground"
              style={{ height: '1.75rem' }}
            >
              {String(hour).padStart(2, '0')}
            </div>

            {/* Cells */}
            {days.map((day, di) => {
              const count = matrix[hour]?.[di] ?? 0
              return (
                <div
                  key={`${hour}-${di}`}
                  className="m-0.5 rounded-sm cursor-default transition-opacity hover:opacity-80"
                  style={{
                    height:           '1.5rem',
                    backgroundColor:  cellColor(count, max_value),
                  }}
                  onMouseEnter={e => {
                    const rect = (e.target as HTMLElement).getBoundingClientRect()
                    setTooltip({ day, hour, count, x: rect.left, y: rect.top })
                  }}
                  onMouseLeave={() => setTooltip(null)}
                />
              )
            })}
          </React.Fragment>
        ))}

      </div>

      {/* Floating tooltip */}
      {tooltip && (
        <div
          className="pointer-events-none fixed z-50 rounded-lg border bg-background px-3 py-2 text-xs shadow-lg"
          style={{ top: tooltip.y - 48, left: tooltip.x + 8 }}
        >
          <span className="font-semibold">{tooltip.day} {String(tooltip.hour).padStart(2, '0')}:00</span>
          <br />
          {tooltip.count} orders
        </div>
      )}
    </div>
  )
}
