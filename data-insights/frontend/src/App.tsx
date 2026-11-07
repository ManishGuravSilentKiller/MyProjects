import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Navbar } from './components/layout/Navbar';
import { FileUploader } from './components/upload/FileUploader';
import { QueryBar } from './components/chat/QueryBar';
import { DashboardGrid } from './components/dashboard/DashboardGrid';
import { DatasetExplorer } from './components/explorer/DatasetExplorer';
import { LivePipelineStepper } from './components/chat/LivePipelineStepper';
import { DescriptiveSection } from './components/dashboard/DescriptiveSection';
import { DiagnosticSection } from './components/dashboard/DiagnosticSection';
import { PrescriptiveSection } from './components/dashboard/PrescriptiveSection';
import { EvidenceDrawer } from './components/dashboard/EvidenceDrawer';
import { CanonicalMappingModal } from './components/upload/CanonicalMappingModal';
import {
  checkHealth,
  fetchDatasets,
  fetchDatasetDetail,
  executeQuery,
  executeQueryStream,
  fetchWidgets,
  pinWidget,
  deleteWidget,
} from './services/api';
import { DatasetSummary, DatasetDetail } from './types/dataset';
import { QueryResponse, PipelineStreamEvent } from './types/analysis';
import { DashboardWidget } from './types/dashboard';
import { LayoutDashboard, Table, AlertTriangle, SlidersHorizontal, Pin } from 'lucide-react';

export const App: React.FC = () => {
  const [datasets, setDatasets] = useState<DatasetSummary[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState<string | null>(null);
  const [selectedDatasetDetail, setSelectedDatasetDetail] = useState<DatasetDetail | null>(null);
  const [currentAnalysis, setCurrentAnalysis] = useState<QueryResponse | null>(null);
  const [widgets, setWidgets] = useState<DashboardWidget[]>([]);
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [isMappingOpen, setIsMappingOpen] = useState(false);
  const [isQueryLoading, setIsQueryLoading] = useState(false);
  const [isPinning, setIsPinning] = useState(false);
  const [backendHealthy, setBackendHealthy] = useState(false);
  const [activeTab, setActiveTab] = useState<'dashboard' | 'explorer'>('dashboard');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Streaming State
  const [currentStage, setCurrentStage] = useState<string>('RESOLVING_CONTEXT');
  const [streamEvents, setStreamEvents] = useState<PipelineStreamEvent[]>([]);
  const [elapsedMs, setElapsedMs] = useState<number>(0);
  const timerRef = useRef<number | null>(null);

  const loadInitialData = useCallback(async () => {
    try {
      const health = await checkHealth();
      setBackendHealthy(health.status === 'healthy');

      const dsList = await fetchDatasets();
      setDatasets(dsList);
      setSelectedDatasetId((current) => (current === null && dsList.length > 0 ? dsList[0].id : current));
    } catch {
      setBackendHealthy(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  // Load detailed metadata & pinned widgets when selected dataset changes
  useEffect(() => {
    if (selectedDatasetId) {
      fetchDatasetDetail(selectedDatasetId).then(setSelectedDatasetDetail).catch(console.error);
      fetchWidgets(selectedDatasetId).then(setWidgets).catch(console.error);
    } else {
      setSelectedDatasetDetail(null);
      setWidgets([]);
      setCurrentAnalysis(null);
    }
  }, [selectedDatasetId]);

  // Query Execution Handler: Stream handles ongoing live activities; Query API fetches report data
  const handleExecuteQuery = async (prompt: string) => {
    if (!selectedDatasetId) return;

    setIsQueryLoading(true);
    setErrorMessage(null);
    setStreamEvents([]);
    setCurrentStage('RESOLVING_CONTEXT');
    setElapsedMs(0);

    const startTime = Date.now();
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = window.setInterval(() => {
      setElapsedMs(Date.now() - startTime);
    }, 50);

    // 1. Initiate real-time pipeline event stream (tracks ongoing activities only)
    const streamPromise = executeQueryStream(
      {
        dataset_id: selectedDatasetId,
        prompt,
      },
      (event: PipelineStreamEvent) => {
        if (event.stage) setCurrentStage(event.stage);
        setStreamEvents((prev) => [...prev, event]);
      },
      () => {
        // Stream activities finalized
        setCurrentStage('COMPLETED');
      },
      (error: string) => {
        console.warn('Stream status:', error);
      }
    );

    // 2. Fetch authoritative structured data response via Query API for report & descriptions
    try {
      const queryResult = await executeQuery({
        dataset_id: selectedDatasetId,
        prompt,
      });

      // Wait for stream activities to complete or gracefully resolve
      await Promise.race([
        streamPromise,
        new Promise((resolve) => setTimeout(resolve, 1500)),
      ]);

      setCurrentAnalysis(queryResult);
      setCurrentStage('COMPLETED');
      if (queryResult.status === 'error') {
        setErrorMessage(queryResult.error_message || 'Query execution encountered an issue');
      }
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : 'Query execution failed');
    } finally {
      setIsQueryLoading(false);
      if (timerRef.current) clearInterval(timerRef.current);
    }
  };

  const handlePinWidget = async () => {
    if (!selectedDatasetId || !currentAnalysis) return;

    setIsPinning(true);
    try {
      const newWidget = await pinWidget({
        dataset_id: selectedDatasetId,
        query_id: currentAnalysis.query_id,
        title: currentAnalysis.chart_spec?.title || currentAnalysis.user_prompt,
        widget_type: 'chart',
        chart_spec: currentAnalysis.chart_spec as unknown as Record<string, unknown>,
        kpi_data: currentAnalysis.kpi_metrics as unknown as Record<string, unknown>,
      });
      setWidgets((prev) => [...prev, newWidget]);
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : 'Failed to pin widget');
    } finally {
      setIsPinning(false);
    }
  };

  const handleDeleteWidget = async (widgetId: string) => {
    try {
      await deleteWidget(widgetId);
      setWidgets((prev) => prev.filter((w) => w.id !== widgetId));
    } catch (err: unknown) {
      console.error(err);
    }
  };

  const handleUploadSuccess = (newDataset: DatasetDetail) => {
    setDatasets((prev) => [newDataset, ...prev]);
    setSelectedDatasetId(newDataset.id);
    setSelectedDatasetDetail(newDataset);
    handleExecuteQuery('Why did our spend increase last quarter and what can we do to reduce costs?');
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Navbar
        datasets={datasets}
        selectedDatasetId={selectedDatasetId}
        onSelectDataset={setSelectedDatasetId}
        onOpenUpload={() => setIsUploadOpen(true)}
        backendHealthy={backendHealthy}
        onRefresh={loadInitialData}
      />

      <main style={{ flex: 1, maxWidth: '1440px', width: '100%', margin: '0 auto', padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        {/* Error Alert Banner */}
        {errorMessage && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: '0.85rem 1.25rem',
              backgroundColor: 'rgba(244, 63, 94, 0.12)',
              border: '1px solid var(--accent-rose)',
              borderRadius: 'var(--radius-md)',
              color: '#fda4af',
              fontSize: '0.875rem',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <AlertTriangle size={18} />
              <span>{errorMessage}</span>
            </div>
            <button
              onClick={() => setErrorMessage(null)}
              style={{ background: 'none', border: 'none', color: 'inherit', cursor: 'pointer', fontSize: '0.8rem' }}
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Natural Language Procurement Query Bar */}
        <QueryBar
          onExecuteQuery={handleExecuteQuery}
          isLoading={isQueryLoading}
          disabled={!selectedDatasetId}
          suggestedFollowUps={currentAnalysis?.suggested_follow_ups}
        />

        {/* Real-time Pipeline Stage Stepper (Active during query processing) */}
        {isQueryLoading && (
          <LivePipelineStepper
            currentStage={currentStage}
            events={streamEvents}
            elapsedMs={elapsedMs}
          />
        )}

        {/* View Switcher Tabs & Schema Mapping Button */}
        {selectedDatasetId && (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: '1px solid var(--border-subtle)', paddingBottom: '0.75rem' }}>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                className={`btn ${activeTab === 'dashboard' ? 'btn-primary' : 'btn-ghost'}`}
                onClick={() => setActiveTab('dashboard')}
              >
                <LayoutDashboard size={16} />
                <span>3-Layer Procurement Intelligence</span>
              </button>
              <button
                className={`btn ${activeTab === 'explorer' ? 'btn-primary' : 'btn-ghost'}`}
                onClick={() => setActiveTab('explorer')}
              >
                <Table size={16} />
                <span>Line-Item Explorer</span>
              </button>
            </div>

            {selectedDatasetDetail && (
              <button
                onClick={() => setIsMappingOpen(true)}
                className="btn btn-ghost"
                style={{ fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}
                title="Review or adjust canonical procurement schema mappings"
              >
                <SlidersHorizontal size={14} className="text-indigo-400" />
                <span>Schema Mapping ({selectedDatasetDetail.base_currency || 'INR'})</span>
              </button>
            )}
          </div>
        )}

        {/* Main Content Area */}
        {!selectedDatasetId ? (
          <div
            className="glass-panel"
            style={{
              padding: '4rem 2rem',
              textAlign: 'center',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              gap: '1rem',
              marginTop: '2rem',
            }}
          >
            <h2 style={{ fontSize: '1.5rem', fontWeight: 700 }}>No Dataset Selected</h2>
            <p style={{ color: 'var(--text-secondary)', maxWidth: '520px', fontSize: '0.95rem' }}>
              Upload your PO or invoice transactions (.csv, .xlsx, or .parquet) to unlock instant sub-second DuckDB analytics, 
              Price-Volume-Mix decomposition, and prescriptive savings actions.
            </p>
            <button className="btn btn-primary" onClick={() => setIsUploadOpen(true)}>
              Upload First Procurement Dataset
            </button>
          </div>
        ) : activeTab === 'dashboard' ? (
          <div>
            {/* Visual Loading & Formatting Placeholders (Active while streaming activities run) */}
            {isQueryLoading && (
              <div className="skeleton-container">
                <div className="layer-section" style={{ opacity: 0.9 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.25rem' }}>
                    <div className="skeleton-box" style={{ width: '38px', height: '38px', borderRadius: 'var(--radius-md)' }} />
                    <div style={{ flex: 1 }}>
                      <div className="skeleton-box" style={{ width: '220px', height: '18px', marginBottom: '0.4rem' }} />
                      <div className="skeleton-box" style={{ width: '360px', height: '13px' }} />
                    </div>
                  </div>
                  <div className="skeleton-box" style={{ width: '100%', height: '44px', marginBottom: '1.5rem', borderRadius: 'var(--radius-md)' }} />
                  <div className="kpi-grid">
                    {[1, 2, 3, 4].map((i) => (
                      <div key={i} className="kpi-card" style={{ height: '85px' }}>
                        <div className="skeleton-box" style={{ width: '75px', height: '12px', marginBottom: '0.5rem' }} />
                        <div className="skeleton-box" style={{ width: '110px', height: '24px' }} />
                      </div>
                    ))}
                  </div>
                  <div className="chart-container-card">
                    <div className="skeleton-box" style={{ width: '100%', height: '300px' }} />
                  </div>
                </div>
              </div>
            )}

            {/* Authoritative 3-Layer Analytics View (Rendered from Query API response) */}
            {currentAnalysis && !isQueryLoading && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                {/* Pin Action Button Header */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                  <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                    Analysis completed in <strong style={{ color: '#34d399', fontFamily: 'var(--font-mono)' }}>{currentAnalysis.execution_time_ms}ms</strong>
                  </span>
                  <button
                    onClick={handlePinWidget}
                    disabled={isPinning}
                    className="btn btn-secondary"
                    style={{ fontSize: '0.8rem', padding: '0.35rem 0.8rem' }}
                  >
                    <Pin size={14} color="#818cf8" />
                    <span>{isPinning ? 'Pinning...' : 'Pin Insight to Dashboard'}</span>
                  </button>
                </div>

                {/* Layer 1: Descriptive Analytics */}
                {currentAnalysis.descriptive && (
                  <DescriptiveSection data={currentAnalysis.descriptive} />
                )}

                {/* Layer 2: Diagnostic Analytics */}
                {currentAnalysis.diagnostic && (
                  <DiagnosticSection data={currentAnalysis.diagnostic} />
                )}

                {/* Layer 3: Prescriptive Analytics */}
                {currentAnalysis.prescriptive && (
                  <PrescriptiveSection
                    data={currentAnalysis.prescriptive}
                    currency={selectedDatasetDetail?.base_currency || currentAnalysis.currency || 'USD'}
                  />
                )}

                {/* Audit Evidence Query Drawer */}
                {currentAnalysis.evidence_queries && currentAnalysis.evidence_queries.length > 0 && (
                  <EvidenceDrawer evidenceQueries={currentAnalysis.evidence_queries} />
                )}
              </div>
            )}

            {/* Pinned Widgets Dashboard Grid */}
            <div style={{ marginTop: '3rem', paddingTop: '2rem', borderTop: '1px solid var(--border-subtle)' }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: '#f8fafc', marginBottom: '1rem' }}>
                Pinned Dashboard Widgets
              </h3>
              <DashboardGrid
                currentAnalysis={null}
                widgets={widgets}
                onPinWidget={handlePinWidget}
                onDeleteWidget={handleDeleteWidget}
                isPinning={isPinning}
              />
            </div>
          </div>
        ) : (
          <DatasetExplorer datasetId={selectedDatasetId} />
        )}
      </main>

      <FileUploader
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onSuccess={handleUploadSuccess}
      />

      {selectedDatasetDetail && (
        <CanonicalMappingModal
          dataset={selectedDatasetDetail}
          isOpen={isMappingOpen}
          onClose={() => setIsMappingOpen(false)}
          onUpdated={(updated) => setSelectedDatasetDetail(updated)}
        />
      )}
    </div>
  );
};

export default App;
