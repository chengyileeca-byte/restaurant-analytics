'use client'

import { Skeleton } from '@/components/ui/skeleton'
import type { MenuEngineeringData, MenuEngineeringItem } from '@/types/api'
import {
  CartesianGrid,
  ReferenceLine,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Legend,
} from 'recharts'

interface Props {
  data:    MenuEngineeringData | null
  loading: boolean
}

const QUADRANT_CONFIG = {
  Star:      { color: '#22c55e', label: '⭐ Star'      },
  Plowhorse: { color: '#3b82f6', label: '🐴 Plowhorse' },
  Puzzle:    { color: '#f59e0b', label: '❓ Puzzle'    },
  Dog:       { color: '#94a3b8', label: '🐶 Dog'       },
} as const

type Quadrant = keyof typeof QUADRANT_CONFIG

// Group items by quadrant for separate <Scatter> series (enables legend)
function groupByQuadrant(items: MenuEngineeringItem[]) {
  const groups: Record<Quadrant, MenuEngineeringItem[]> = {
    Star: [], Plowhorse: [], Puzzle: [], Dog: [],
  }
  for (const item of items) {
    groups[item.quadrant].push(item)
  }
  return groups
}

interface CustomTooltipProps {
  active?:  boolean
  payload?: Array<{ payload: MenuEngineeringItem }>
}
function CustomTooltip({ active, payload }: CustomTooltipProps) {
  if (!active || !payload?.length) return null
  const item = payload[0].payload
  const cfg  = QUADRANT_CONFIG[item.quadrant]
  return (
    <div className="rounded-lg border bg-background p-3 shadow-md text-sm space-y-1">
      <p className="font-semibold">{item.item_name}</p>
      <p className="text-muted-foreground">Volume: {item.volume.toLocaleString()}</p>
      <p className="text-muted-foreground">Revenue: ${item.revenue.toLocaleString('en-US', { minimumFractionDigits: 2 })}</p>
      <span
        className="inline-block rounded px-2 py-0.5 text-white text-xs font-medium"
        style={{ backgroundColor: cfg.color }}
      >
        {cfg.label}
      </span>
    </div>
  )
}

export function MenuEngineering({ data, loading }: Props) {
  if (loading) {
    return <Skeleton className="h-[420px] w-full rounded-xl" />
  }
  if (!data || data.items.length === 0) {
    return (
      <div className="flex h-[420px] items-center justify-center text-muted-foreground">
        No data
      </div>
    )
  }

  const groups = groupByQuadrant(data.items)

  return (
    <div className="space-y-3">
      {/* Quadrant labels overlay description */}
      <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
        {(Object.keys(QUADRANT_CONFIG) as Quadrant[]).map(q => (
          <div key={q} className="flex items-center gap-1.5">
            <span className="inline-block h-3 w-3 rounded-full" style={{ backgroundColor: QUADRANT_CONFIG[q].color }} />
            <span>{QUADRANT_CONFIG[q].label}</span>
          </div>
        ))}
      </div>

      <ResponsiveContainer width="100%" height={400}>
        <ScatterChart margin={{ top: 16, right: 24, bottom: 16, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey="volume"
            name="Volume"
            type="number"
            label={{ value: 'Volume (Qty)', position: 'insideBottomRight', offset: -8, fontSize: 12 }}
            tick={{ fontSize: 11 }}
          />
          <YAxis
            dataKey="revenue"
            name="Revenue"
            type="number"
            tickFormatter={v => `$${(v / 1000).toFixed(0)}k`}
            label={{ value: 'Revenue', angle: -90, position: 'insideLeft', fontSize: 12 }}
            tick={{ fontSize: 11 }}
          />
          {/* Median crosshairs */}
          <ReferenceLine x={data.vol_median} stroke="#64748b" strokeDasharray="6 3" strokeWidth={1.5} />
          <ReferenceLine y={data.rev_median} stroke="#64748b" strokeDasharray="6 3" strokeWidth={1.5} />

          <Tooltip content={<CustomTooltip />} />

          {(Object.keys(groups) as Quadrant[]).map(q => (
            <Scatter
              key={q}
              name={QUADRANT_CONFIG[q].label}
              data={groups[q]}
              fill={QUADRANT_CONFIG[q].color}
              fillOpacity={0.8}
              r={5}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}
