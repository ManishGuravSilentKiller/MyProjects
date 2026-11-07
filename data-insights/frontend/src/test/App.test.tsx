import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import App from '../App';

describe('Data Insights App Component', () => {
  it('renders navbar and brand title', async () => {
    render(<App />);
    expect(screen.getByText('Data Insights')).toBeInTheDocument();
    expect(screen.getByText('Upload Dataset')).toBeInTheDocument();
  });

  it('loads datasets and displays dataset option in selector', async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText(/Sample Q3 Sales/)).toBeInTheDocument();
    });
  });

  it('renders the natural language query input bar', async () => {
    render(<App />);
    await waitFor(() => {
      expect(screen.getByPlaceholderText(/Ask any question about your data/)).toBeInTheDocument();
    });
  });
});
