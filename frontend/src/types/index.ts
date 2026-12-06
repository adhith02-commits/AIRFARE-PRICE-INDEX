export interface LatestIndexData {
  index_date: string;
  base_period_code: string;
  base_period_label: string;
  base_index_value: number;
  methodology_version: string;
  aggregation_method: string;
  index_arithmetic_inclusive: number;
  index_arithmetic_exclusive: number;
  index_geometric_inclusive: number;
  index_geometric_exclusive: number;
  primary_index: number;
  daily_change_pct: number | null;
  weekly_change_pct: number | null;
  monthly_change_pct: number | null;
  yoy_change_pct: number | null;
  yoy_status: string;
  routes_covered: number;
  total_observations: number;
  latest_day_observations: number;
  active_sources_count: number;
  last_collection_at: string | null;
  data_quality_score: number;
  synthetic_demo_mode: boolean;
  disclaimer: string;
}

export interface IndexHistoryItem {
  index_date: string;
  index_arithmetic_inclusive: number;
  index_arithmetic_exclusive: number;
  index_geometric_inclusive: number;
  index_geometric_exclusive: number;
  daily_change_pct: number | null;
  weekly_change_pct: number | null;
  monthly_change_pct: number | null;
  routes_covered: number;
  total_observations: number;
  data_quality_score: number;
  is_synthetic: boolean;
}

export interface AirportItem {
  id: number;
  iata_code: string;
  name: string;
  city: string;
  state: string;
  region: string;
  latitude: number;
  longitude: number;
}

export interface RouteItem {
  id: number;
  route_code: string;
  name: string;
  origin: AirportItem;
  destination: AirportItem;
  distance_km: number;
  region_pair: string;
  annual_passengers_est: number;
  weight: number;
  is_active: boolean;
  booking_windows: string[];
  latest_index_inclusive: number | null;
  latest_index_exclusive: number | null;
  avg_total_fare: number | null;
  avg_base_fare: number | null;
  avg_taxes: number | null;
  min_fare: number | null;
  max_fare: number | null;
  volatility_cv: number | null;
  observation_count: number;
  is_synthetic: boolean;
}

export interface SourceItem {
  id: number;
  code: string;
  name: string;
  source_type: string;
  adapter_class: string;
  is_enabled: boolean;
  is_synthetic_only: boolean;
  integration_status: string;
  robots_txt_policy: string;
  rate_limit_rpm: number;
  schedule_cron: string;
  attribution_text: string;
  last_success_at: string | null;
  observations_count: number;
  avg_response_ms: number;
  error_rate_pct: number;
  availability_pct: number;
  health_status: string;
}

export interface UserInfo {
  id: number;
  email: string;
  full_name: string;
  organization: string;
  role: string;
  is_active: boolean;
  last_login_at: string | null;
}

