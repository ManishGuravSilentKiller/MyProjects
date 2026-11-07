import '@testing-library/jest-dom';
import { vi } from 'vitest';

// Mock fetch globally for Vitest
globalThis.fetch = vi.fn().mockImplementation((url: string) => {
  if (url.includes('/api/health')) {
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve({ status: 'healthy', service: 'data-insights-backend' }),
    });
  }
  if (url.includes('/api/datasets')) {
    return Promise.resolve({
      ok: true,
      json: () =>
        Promise.resolve([
          {
            id: 'test-dataset-1',
            name: 'Sample Q3 Sales',
            original_filename: 'sales.csv',
            file_format: 'csv',
            file_size_bytes: 1024,
            row_count: 500,
            column_count: 5,
          },
        ]),
    });
  }
  if (url.includes('/api/dashboards/widgets')) {
    return Promise.resolve({
      ok: true,
      json: () => Promise.resolve([]),
    });
  }
  return Promise.resolve({
    ok: true,
    json: () => Promise.resolve({}),
  });
});
