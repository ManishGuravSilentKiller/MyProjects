import { ChartSpec, KPIMetric } from './analysis';

export interface DashboardWidget {
  id: string;
  dataset_id: string;
  query_id?: string;
  title: string;
  widget_type: 'chart' | 'kpi' | 'table';
  chart_spec?: ChartSpec;
  kpi_data?: KPIMetric[];
  grid_position: {
    x: number;
    y: number;
    w: number;
    h: number;
  };
  created_at?: string;
  updated_at?: string;
}
