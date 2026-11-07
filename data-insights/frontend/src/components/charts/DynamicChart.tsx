import React, { useMemo } from 'react';
import ReactECharts from 'echarts-for-react';
import { ChartSpec } from '../../types/analysis';

interface DynamicChartProps {
  spec: ChartSpec;
  height?: string;
}

export const DynamicChart: React.FC<DynamicChartProps> = ({ spec, height = '350px' }) => {
  const options = useMemo(() => {
    // If backend provided full echarts_options, merge with defaults
    const custom = (spec.echarts_options || {}) as Record<string, any>;

    const customTitleText = typeof custom.title === 'string'
      ? custom.title
      : custom.title?.text;

    const displayTitle = spec.title || customTitleText || 'Analysis Result';

    // Prioritize series from custom if non-empty, otherwise spec.series
    const rawSeries = (Array.isArray(custom.series) && custom.series.length > 0)
      ? custom.series
      : (Array.isArray(spec.series) ? spec.series : []);

    const xAxisCustom = custom.xAxis || spec.x_axis;
    const yAxisCustom = custom.yAxis || spec.y_axis;

    const baseOptions = {
      backgroundColor: 'transparent',
      title: {
        text: displayTitle,
        textStyle: {
          color: '#f8fafc',
          fontFamily: "'Plus Jakarta Sans', sans-serif",
          fontSize: 15,
          fontWeight: '600',
        },
        subtext: spec.description || custom.title?.subtext,
        subtextStyle: {
          color: '#94a3b8',
          fontSize: 12,
        },
        top: 0,
        left: 0,
      },
      tooltip: {
        trigger: spec.chart_type === 'pie' ? 'item' : 'axis',
        backgroundColor: '#0f172a',
        borderColor: 'rgba(255, 255, 255, 0.1)',
        textStyle: { color: '#f8fafc', fontSize: 12 },
        borderRadius: 8,
        ...(custom.tooltip || {}),
      },
      grid: {
        top: 60,
        left: '3%',
        right: '4%',
        bottom: '3%',
        containLabel: true,
        ...(custom.grid || {}),
      },
      color: ['#6366f1', '#38bdf8', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'],
      xAxis:
        spec.chart_type !== 'pie'
          ? {
              type: 'category',
              axisLine: { lineStyle: { color: 'rgba(255, 255, 255, 0.1)' } },
              axisLabel: { color: '#94a3b8' },
              ...(xAxisCustom || {}),
            }
          : undefined,
      yAxis:
        spec.chart_type !== 'pie'
          ? {
              type: 'value',
              splitLine: { lineStyle: { color: 'rgba(255, 255, 255, 0.05)' } },
              axisLabel: { color: '#94a3b8' },
              ...(yAxisCustom || {}),
            }
          : undefined,
      series: rawSeries.map((s: any) => ({
        smooth: true,
        itemStyle: { borderRadius: (s.type || spec.chart_type) === 'bar' ? [4, 4, 0, 0] : 0 },
        ...s,
        type: s.type || spec.chart_type || 'bar',
      })),
    };

    return baseOptions;
  }, [spec]);

  return (
    <div style={{ width: '100%', height }}>
      <ReactECharts
        option={options}
        style={{ width: '100%', height: '100%' }}
        theme="dark"
        opts={{ renderer: 'svg' }}
      />
    </div>
  );
};
