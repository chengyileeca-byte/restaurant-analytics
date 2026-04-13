// API response types — mirrors backend/app/schemas/analytics.py exactly

export interface SalesSummary {
  total_revenue:  number
  total_orders:   number
  aov:            number
  revenue_delta:  number | null
  orders_delta:   number | null
  aov_delta:      number | null
  date_from:      string
  date_to:        string
}

export interface MenuEngineeringItem {
  item_name: string
  volume:    number
  revenue:   number
  quadrant:  'Star' | 'Plowhorse' | 'Puzzle' | 'Dog'
}

export interface MenuEngineeringData {
  items:      MenuEngineeringItem[]
  vol_median: number
  rev_median: number
}

export interface HeatmapData {
  matrix:    number[][]   // [24 hours][7 days], index 0 = Mon
  hours:     number[]
  days:      string[]
  max_value: number
}

export interface CustomerSummary {
  total_members:     number
  repeat_customers:  number
  repeat_rate:       number
  new_revenue:       number
  returning_revenue: number
}

export interface ChurnedCustomer {
  user_id:               string
  visit_count:           number
  last_visit:            string   // ISO date
  days_since_last_visit: number
}

export interface ChurnListData {
  threshold_days: number
  reference_date: string
  customers:      ChurnedCustomer[]
}

export type RfmSegment = 'VIP' | 'Potential' | 'New' | 'At-Risk' | 'Lost'

export interface RfmCustomer {
  user_id:      string
  recency_days: number
  frequency:    number
  monetary:     number
  tenure_days:  number
  segment:      RfmSegment
}

export interface RfmSegmentCount {
  segment: RfmSegment
  count:   number
}

export interface VipFavoriteItem {
  item_name: string
  total_qty: number
}

export interface RfmData {
  segment_counts: RfmSegmentCount[]
  vip_customers:  RfmCustomer[]
  vip_favorites:  VipFavoriteItem[]
}

export interface UploadResult {
  success:       boolean
  batch_id:      string
  rows_in_file:  number
  rows_uploaded: number
  rows_skipped:  number
  duration_ms:   number
  errors:        Array<{ row_index?: number; field?: string; message: string }>
}
