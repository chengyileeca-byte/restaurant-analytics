'use client'

import { Skeleton } from '@/components/ui/skeleton'
import type { ChurnListData, CustomerSummary, RfmData } from '@/types/api'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

interface Props {
  summary: CustomerSummary | null
  churn:   ChurnListData   | null
  rfm:     RfmData         | null
  loading: boolean
}

const DONUT_COLORS = ['#3b82f6', '#22c55e']
const CHURN_LIMIT  = 50
const VIP_LIMIT    = 20

const SEGMENT_ORDER = ['VIP', 'Potential', 'New', 'At-Risk', 'Lost'] as const

export function CustomerRadar({ summary, churn, rfm, loading }: Props) {
  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-[320px] w-full rounded-xl" />
        <Skeleton className="h-[240px] w-full rounded-xl" />
        <Skeleton className="h-[400px] w-full rounded-xl" />
      </div>
    )
  }

  // ── Section 1: New vs Returning Revenue Donut ──────────────
  const donutData = summary
    ? [
        { name: 'New',       value: summary.new_revenue       },
        { name: 'Returning', value: summary.returning_revenue },
      ]
    : []

  // ── Section 3: RFM segment bar data in fixed order ─────────
  const segmentData = rfm
    ? SEGMENT_ORDER.map(seg => {
        const found = rfm.segment_counts.find(s => s.segment === seg)
        return { segment: seg, count: found?.count ?? 0 }
      })
    : []

  return (
    <div className="space-y-10">

      {/* ── 1. New vs Returning Revenue Donut ── */}
      <div className="space-y-2">
        <h2 className="font-semibold">New vs Returning Revenue</h2>
        {!summary ? (
          <div className="flex h-[280px] items-center justify-center text-muted-foreground">No data</div>
        ) : (
          <>
            <ResponsiveContainer width="100%" height={280}>
              <PieChart>
                <Pie
                  data={donutData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius="50%"
                  outerRadius="75%"
                  paddingAngle={3}
                >
                  {donutData.map((_, i) => (
                    <Cell key={i} fill={DONUT_COLORS[i % DONUT_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(v) => typeof v === 'number' ? `$${v.toLocaleString('en-US', { minimumFractionDigits: 2 })}` : v} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
            <p className="text-xs text-muted-foreground text-center">
              Tracked members: {summary.total_members.toLocaleString()} |{' '}
              Returning: {summary.repeat_customers.toLocaleString()} |{' '}
              Repeat rate: {(summary.repeat_rate * 100).toFixed(1)}%
            </p>
          </>
        )}
      </div>

      {/* ── 2. Churn List ── */}
      <div className="space-y-2">
        <h2 className="font-semibold">Churned Regulars</h2>
        {!churn ? (
          <div className="flex h-[120px] items-center justify-center text-muted-foreground">No data</div>
        ) : churn.customers.length === 0 ? (
          <p className="rounded-md bg-green-50 px-4 py-3 text-sm text-green-700 dark:bg-green-950 dark:text-green-300">
            No churned regulars at this time!
          </p>
        ) : (
          <>
            <p className="text-sm text-amber-600 dark:text-amber-400">
              {churn.customers.length} regulars have not returned in over {churn.threshold_days} days.
            </p>
            <p className="text-xs text-muted-foreground">
              Showing {Math.min(churn.customers.length, CHURN_LIMIT)} / {churn.customers.length}
            </p>
            <div className="overflow-x-auto rounded-md border">
              <table className="w-full text-sm">
                <thead className="bg-muted/50 text-xs font-medium text-muted-foreground">
                  <tr>
                    <th className="px-3 py-2 text-left">User_ID</th>
                    <th className="px-3 py-2 text-right">Visits</th>
                    <th className="px-3 py-2 text-right">Last Visit</th>
                    <th className="px-3 py-2 text-right">Days Since Last Visit</th>
                  </tr>
                </thead>
                <tbody>
                  {churn.customers.slice(0, CHURN_LIMIT).map((c, i) => (
                    <tr key={c.user_id} className={i % 2 === 0 ? 'bg-background' : 'bg-muted/20'}>
                      <td className="px-3 py-1.5 font-mono text-xs">{c.user_id}</td>
                      <td className="px-3 py-1.5 text-right">{c.visit_count}</td>
                      <td className="px-3 py-1.5 text-right">{c.last_visit}</td>
                      <td className="px-3 py-1.5 text-right">{c.days_since_last_visit}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>

      {/* ── 3. RFM Segments ── */}
      <div className="space-y-4">
        <h2 className="font-semibold">RFM Segments</h2>
        {!rfm ? (
          <div className="flex h-[200px] items-center justify-center text-muted-foreground">No data</div>
        ) : (
          <>
            {/* Segment bar chart */}
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={segmentData} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="segment" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Customers" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>

            {/* VIP customer table */}
            {rfm.vip_customers.length > 0 && (
              <div className="space-y-1">
                <h3 className="text-sm font-medium">VIP Customers</h3>
                <p className="text-xs text-muted-foreground">
                  Showing {Math.min(rfm.vip_customers.length, VIP_LIMIT)} / {rfm.vip_customers.length}
                </p>
                <div className="overflow-x-auto rounded-md border">
                  <table className="w-full text-sm">
                    <thead className="bg-muted/50 text-xs font-medium text-muted-foreground">
                      <tr>
                        <th className="px-3 py-2 text-left">user_id</th>
                        <th className="px-3 py-2 text-right">recency_days</th>
                        <th className="px-3 py-2 text-right">frequency</th>
                        <th className="px-3 py-2 text-right">monetary</th>
                        <th className="px-3 py-2 text-right">tenure_days</th>
                        <th className="px-3 py-2 text-center">segment</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rfm.vip_customers.slice(0, VIP_LIMIT).map((c, i) => (
                        <tr key={c.user_id} className={i % 2 === 0 ? 'bg-background' : 'bg-muted/20'}>
                          <td className="px-3 py-1.5 font-mono text-xs">{c.user_id}</td>
                          <td className="px-3 py-1.5 text-right">{c.recency_days}</td>
                          <td className="px-3 py-1.5 text-right">{c.frequency}</td>
                          <td className="px-3 py-1.5 text-right">${c.monetary.toLocaleString('en-US', { minimumFractionDigits: 2 })}</td>
                          <td className="px-3 py-1.5 text-right">{c.tenure_days}</td>
                          <td className="px-3 py-1.5 text-center">
                            <span className="rounded-full bg-violet-100 px-2 py-0.5 text-xs font-medium text-violet-700 dark:bg-violet-900 dark:text-violet-300">
                              {c.segment}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* VIP favorite items horizontal bar chart */}
            {rfm.vip_favorites.length > 0 && (
              <div className="space-y-1">
                <h3 className="text-sm font-medium">VIP Favorite Items</h3>
                <ResponsiveContainer width="100%" height={rfm.vip_favorites.length * 32 + 40}>
                  <BarChart
                    layout="vertical"
                    data={[...rfm.vip_favorites].reverse()}
                    margin={{ top: 4, right: 24, bottom: 4, left: 8 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="item_name" tick={{ fontSize: 11 }} width={110} />
                    <Tooltip formatter={(v) => [`${v} units`, 'Qty']} />
                    <Bar dataKey="total_qty" name="Total Qty" fill="#22c55e" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </>
        )}
      </div>

    </div>
  )
}
