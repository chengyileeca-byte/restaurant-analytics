import type { ChurnListData, CustomerSummary, HeatmapData, MenuEngineeringData, RfmData, SalesSummary, UploadResult } from '@/types/api'

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init)
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API ${res.status}: ${text}`)
  }
  return res.json() as Promise<T>
}

function dateParams(from?: string, to?: string): string {
  const p = new URLSearchParams()
  if (from) p.set('date_from', from)
  if (to)   p.set('date_to',   to)
  const s = p.toString()
  return s ? `?${s}` : ''
}

export async function fetchSalesSummary(from?: string, to?: string): Promise<SalesSummary> {
  return apiFetch<SalesSummary>(`/api/v1/sales-summary${dateParams(from, to)}`)
}

export async function fetchMenuEngineering(
  dishTypes?: string[],
  from?: string,
  to?: string,
): Promise<MenuEngineeringData> {
  const p = new URLSearchParams()
  if (dishTypes?.length) dishTypes.forEach(d => p.append('dish_type', d))
  if (from) p.set('date_from', from)
  if (to)   p.set('date_to',   to)
  const qs = p.toString() ? `?${p.toString()}` : ''
  return apiFetch<MenuEngineeringData>(`/api/v1/product/menu-engineering${qs}`)
}

export async function fetchHeatmap(from?: string, to?: string): Promise<HeatmapData> {
  return apiFetch<HeatmapData>(`/api/v1/ops/heatmap${dateParams(from, to)}`)
}

export async function fetchCustomerSummary(from?: string, to?: string): Promise<CustomerSummary> {
  return apiFetch<CustomerSummary>(`/api/v1/customer/summary${dateParams(from, to)}`)
}

export async function fetchChurnList(
  thresholdDays = 90, from?: string, to?: string,
): Promise<ChurnListData> {
  const p = new URLSearchParams()
  p.set('threshold_days', String(thresholdDays))
  if (from) p.set('date_from', from)
  if (to)   p.set('date_to',   to)
  return apiFetch<ChurnListData>(`/api/v1/customer/churn?${p.toString()}`)
}

export async function fetchRfm(from?: string, to?: string): Promise<RfmData> {
  return apiFetch<RfmData>(`/api/v1/customer/rfm${dateParams(from, to)}`)
}

export async function uploadSalesCsv(file: File): Promise<UploadResult> {
  const body = new FormData()
  body.append('file', file)
  return apiFetch<UploadResult>('/api/v1/upload-sales', { method: 'POST', body })
}
