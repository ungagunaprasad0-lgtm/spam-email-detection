import React from 'react';
import { afterEach, expect, test, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App.jsx';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });
function mockServer(fail = false) {
  vi.stubGlobal('fetch', vi.fn(async (url, options) => {
    const body = url.endsWith('/health') ? { model_ready: true } : url.endsWith('/model') ? { model: 'MultinomialNB' } : url.endsWith('/history') ? [] : url.endsWith('/stats') ? { total: 0, spam: 0, legitimate: 0 } : fail ? { detail: 'Model unavailable' } : { prediction: 'SPAM', spam_probability: .95, warning: 'Model estimate.' };
    return { ok: !(fail && options?.method === 'POST'), json: async () => body };
  }));
}
test('analyzes a sample, displays result, and defaults to private mode', async () => {
  mockServer(); render(<App/>);
  fireEvent.click(screen.getByRole('button', { name: /Spam email/ }));
  const button = screen.getByRole('button', { name: 'Analyze email' });
  await waitFor(() => expect(button).toBeEnabled());
  fireEvent.click(button);
  expect(await screen.findByText('Likely spam')).toBeInTheDocument();
  expect(screen.getByText('95.0%')).toBeInTheDocument();
  const request = fetch.mock.calls.find(([url]) => url.endsWith('/predict'));
  expect(JSON.parse(request[1].body).save_history).toBe(false);
  fireEvent.change(screen.getByLabelText('Email content'), { target: { value: 'Updated email' } });
  expect(screen.queryByText('Likely spam')).not.toBeInTheDocument();
});
test('shows server errors and allows retry', async () => {
  mockServer(true); render(<App/>);
  fireEvent.click(screen.getByRole('button', { name: /Spam email/ }));
  const button = screen.getByRole('button', { name: 'Analyze email' });
  await waitFor(() => expect(button).toBeEnabled());
  fireEvent.click(button);
  expect(await screen.findByRole('alert')).toHaveTextContent('Model unavailable');
  expect(button).toBeEnabled();
});
test('opens history with an informative empty state', async () => {
  mockServer(); render(<App/>);
  fireEvent.click(screen.getByRole('button', { name: 'Scan history' }));
  expect(await screen.findByText('No saved scans yet')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: 'Clear history' })).toBeDisabled();
});
