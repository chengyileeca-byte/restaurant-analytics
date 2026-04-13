'use client'

import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import type { SalesSummary } from '@/types/api'

interface Props {
  data:    SalesSummary | null
  loading: boolean
}

function fmt(n: number, type: 'currency' | 'integer' | 'decimal'): string {
  if (type === 'currency') return `$${n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
  if (type === 'integer')  return n.toLocaleString('en-US')
  return `$${n.toFixed(2)}`
}

interface DeltaBadgeProps { delta: number | null; type: 'currency' | 'integer' | 'decimal' }
function DeltaBadge({ delta, type }: DeltaBadgeProps) {
  if (delta === null) return null
  const positive = delta >= 0
  const label = (positive ? '+' : '') + fmt(delta, type)
  return (
    <Badge
      variant="outline"
      className={`text-xs font-medium ${positive ? 'border-emerald-500 text-emerald-600' : 'border-red-400 text-red-500'}`}
    >
      {label}
    </Badge>
  )
}

interface MetricCardProps {
  title:   string
  value:   string
  delta:   number | null
  type:    'currency' | 'integer' | 'decimal'
  loading: boolean
}
function MetricCard({ title, value, delta, type, loading }: MetricCardProps) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-1">
        {loading ? (
          <>
            <Skeleton className="h-8 w-32" />
            <Skeleton className="h-5 w-20" />
          </>
        ) : (
          <>
            <p className="text-3xl font-bold tracking-tight">{value}</p>
            <DeltaBadge delta={delta} type={type} />
          </>
        )}
      </CardContent>
    </Card>
  )
}

export function KpiCards({ data, loading }: Props) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <MetricCard
        title="Total Revenue"
        value={data ? fmt(data.total_revenue, 'currency') : '—'}
        delta={data?.revenue_delta ?? null}
        type="currency"
        loading={loading}
      />
      <MetricCard
        title="Total Orders"
        value={data ? fmt(data.total_orders, 'integer') : '—'}
        delta={data?.orders_delta ?? null}
        type="integer"
        loading={loading}
      />
      <MetricCard
        title="Avg Order Value (AOV)"
        value={data ? fmt(data.aov, 'decimal') : '—'}
        delta={data?.aov_delta ?? null}
        type="decimal"
        loading={loading}
      />
    </div>
  )
}
