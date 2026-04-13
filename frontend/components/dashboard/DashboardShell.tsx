'use client'

import { Separator } from '@/components/ui/separator'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { fetchChurnList, fetchCustomerSummary, fetchHeatmap, fetchMenuEngineering, fetchRfm, fetchSalesSummary } from '@/lib/api'
import type { ChurnListData, CustomerSummary, HeatmapData, MenuEngineeringData, RfmData, SalesSummary } from '@/types/api'
import { useCallback, useEffect, useState } from 'react'
import { CustomerRadar } from './CustomerRadar'
import { KpiCards } from './KpiCards'
import { MenuEngineering } from './MenuEngineering'
import { OpsHeatmap } from './OpsHeatmap'
import { UploadCsv } from './UploadCsv'

export function DashboardShell() {
  const [summary,     setSummary]     = useState<SalesSummary | null>(null)
  const [menuData,    setMenuData]    = useState<MenuEngineeringData | null>(null)
  const [heatmapData, setHeatmapData] = useState<HeatmapData | null>(null)

  const [summaryLoading,  setSummaryLoading]  = useState(true)
  const [menuLoading,     setMenuLoading]     = useState(true)
  const [heatmapLoading,  setHeatmapLoading]  = useState(true)

  const [customerSummary, setCustomerSummary] = useState<CustomerSummary | null>(null)
  const [churnData,       setChurnData]       = useState<ChurnListData   | null>(null)
  const [rfmData,         setRfmData]         = useState<RfmData         | null>(null)
  const [customerLoading, setCustomerLoading] = useState(true)

  const loadSummary = useCallback(async () => {
    setSummaryLoading(true)
    try {
      setSummary(await fetchSalesSummary())
    } catch (e) {
      console.error('fetchSalesSummary:', e)
    } finally {
      setSummaryLoading(false)
    }
  }, [])

  const loadMenuEngineering = useCallback(async () => {
    setMenuLoading(true)
    try {
      setMenuData(await fetchMenuEngineering())
    } catch (e) {
      console.error('fetchMenuEngineering:', e)
    } finally {
      setMenuLoading(false)
    }
  }, [])

  const loadHeatmap = useCallback(async () => {
    setHeatmapLoading(true)
    try {
      setHeatmapData(await fetchHeatmap())
    } catch (e) {
      console.error('fetchHeatmap:', e)
    } finally {
      setHeatmapLoading(false)
    }
  }, [])

  const loadCustomer = useCallback(async () => {
    setCustomerLoading(true)
    try {
      const [cs, ch, rf] = await Promise.all([
        fetchCustomerSummary(),
        fetchChurnList(),
        fetchRfm(),
      ])
      setCustomerSummary(cs)
      setChurnData(ch)
      setRfmData(rf)
    } catch (e) {
      console.error('fetchCustomer:', e)
    } finally {
      setCustomerLoading(false)
    }
  }, [])

  // Load all data on mount
  useEffect(() => {
    loadSummary()
    loadMenuEngineering()
    loadHeatmap()
    loadCustomer()
  }, [loadSummary, loadMenuEngineering, loadHeatmap, loadCustomer])

  // After a successful upload, refresh KPI data
  const onUploadSuccess = useCallback(() => {
    loadSummary()
    loadMenuEngineering()
    loadHeatmap()
    loadCustomer()
  }, [loadSummary, loadMenuEngineering, loadHeatmap, loadCustomer])

  return (
    <div className="min-h-screen bg-background">
      {/* Top bar */}
      <header className="border-b">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div>
            <h1 className="text-xl font-bold tracking-tight">Analytics Dashboard</h1>
            <p className="text-xs text-muted-foreground">Project Phoenix</p>
          </div>
          <UploadCsv onSuccess={onUploadSuccess} />
        </div>
      </header>

      {/* Main content */}
      <main className="mx-auto max-w-7xl space-y-6 px-6 py-6">
        {/* KPI Cards — always visible */}
        <KpiCards data={summary} loading={summaryLoading} />

        <Separator />

        {/* Tab panels */}
        <Tabs defaultValue="overview">
          <TabsList className="mb-4">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="product">Product</TabsTrigger>
            <TabsTrigger value="ops">Ops</TabsTrigger>
            <TabsTrigger value="customer">Customer</TabsTrigger>
          </TabsList>

          <TabsContent value="overview">
            <div className="grid gap-6 md:grid-cols-2">
              <div className="space-y-2">
                <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
                  Menu Engineering
                </h2>
                <MenuEngineering data={menuData} loading={menuLoading} />
              </div>
              <div className="space-y-2">
                <h2 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">
                  Busy Times
                </h2>
                <OpsHeatmap data={heatmapData} loading={heatmapLoading} />
              </div>
            </div>
          </TabsContent>

          <TabsContent value="product">
            <div className="space-y-2">
              <h2 className="font-semibold">Menu Engineering — 4-Quadrant Analysis</h2>
              <p className="text-sm text-muted-foreground">
                X-axis: Volume &nbsp; Y-axis: Total Revenue &nbsp; Dashed lines: Median thresholds
              </p>
              <MenuEngineering data={menuData} loading={menuLoading} />
            </div>
          </TabsContent>

          <TabsContent value="ops">
            <div className="space-y-2">
              <h2 className="font-semibold">Busy Times Heatmap</h2>
              <p className="text-sm text-muted-foreground">
                Each cell shows the unique order count for that time slot. Darker = busier.
              </p>
              <OpsHeatmap data={heatmapData} loading={heatmapLoading} />
            </div>
          </TabsContent>

          <TabsContent value="customer">
            <CustomerRadar
              summary={customerSummary}
              churn={churnData}
              rfm={rfmData}
              loading={customerLoading}
            />
          </TabsContent>
        </Tabs>
      </main>
    </div>
  )
}
