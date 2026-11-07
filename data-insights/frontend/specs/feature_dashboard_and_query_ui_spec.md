# Frontend UI Specification: Analytical Querying, ECharts Visualizations & Dashboard

> **Feature Identifier**: `feature_dashboard_and_query_ui`  
> **Status**: Approved & Baseline  
> **Target Release**: v0.1.0  
> **Scope**: React + TypeScript + Vite UI Application

---

## 1. UI Overview & Layout Architecture
A dark-mode glassmorphic single-page workspace with 3 coordinated sections:
1. **Header & Dataset Selector**: Displays active dataset, row/column counts, and quick file upload button.
2. **Interactive Query Bar**: Natural language query prompt with suggested sample questions (e.g. *"Breakdown revenue by category"*, *"Show top 5 items"*).
3. **Dynamic Dashboard & Tabular Explorer**:
   - **Insights Summary Card**: Bullet-point insights and execution time.
   - **Interactive ECharts Container**: Dynamic bar, line, area, or pie visualization.
   - **KPI Metric Strip**: Clean highlighted metrics with change indicators.
   - **Dataset Raw Table**: TanStack Table v8 explorer with sorting and pagination.

---

## 2. TypeScript State Interfaces
```typescript
interface DatasetSummary {
  id: string;
  name: string;
  original_filename: string;
  file_format: string;
  file_size_bytes: number;
  row_count: number;
  column_count: number;
}

interface QueryResult {
  query_id: string;
  user_prompt: string;
  generated_sql?: string;
  execution_time_ms: number;
  insights_summary: string;
  chart_spec?: ChartSpec;
  kpi_metrics: KPIMetric[];
}
```

---

## 3. Visualization Standard (Apache ECharts)
- Uses `echarts-for-react` wrapper.
- Automatic window resize listener.
- Dark theme styling with tailored color palette: `#6366f1`, `#38bdf8`, `#10b981`, `#f59e0b`, `#ec4899`.
- Axis pointer tooltips and responsive data zoom.

---

## 4. Vitest Component Testing Scenarios
- `App.test.tsx`:
  - Renders application title and navigation bar.
  - Renders upload dropzone and query input.
  - Successfully submits mock query and renders ECharts container.
