import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ChatWidget } from '@/components/chatbot/ChatWidget';

describe('ChatWidget', () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it('opens, sends a message, displays streamed response and source citations', async () => {
    const encoder = new TextEncoder();
    const sseChunks = [
      `data: ${JSON.stringify({
        type: 'meta',
        mode: 'retrieval_only',
        grounded: true,
        session_id: 'test-session',
        interaction_id: 42,
        sources: [
          {
            title: 'AIEMS Courses & Departments',
            source_file: 'courses_and_departments.txt',
            source_url: 'https://aiems.edu.in/admissions/',
            category: 'Academics',
            excerpt: 'AIEMS offers B.E. programs in CSE, AIML, ISE, ECE, Mechanical, and Civil.',
            score: 0.87,
          },
        ],
      })}\n\n`,
      `data: ${JSON.stringify({
        type: 'token',
        content: 'AIEMS offers B.E., MBA, M.Tech, and Diploma programs.',
      })}\n\n`,
      `data: ${JSON.stringify({ type: 'done' })}\n\n`,
    ];

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/health')) {
        return new Response(
          JSON.stringify({
            status: 'ok',
            llm_provider: 'retrieval_only',
            embedding_model: 'sentence-transformers/all-MiniLM-L6-v2',
            indexed_chunks: 18,
            documents_count: 6,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        );
      }
      if (url.includes('/api/chat/stream')) {
        const stream = new ReadableStream({
          start(controller) {
            sseChunks.forEach((chunk) => controller.enqueue(encoder.encode(chunk)));
            controller.close();
          },
        });
        return new Response(stream, {
          status: 200,
          headers: { 'Content-Type': 'text/event-stream' },
        });
      }
      if (url.includes('/api/feedback')) {
        return new Response(JSON.stringify({ status: 'saved' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      throw new Error(`Unexpected fetch: ${url}`);
    });

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /Ask AURA — AIEMS AI Assistant/i }));
    expect(
      screen.getByRole('dialog', { name: /AURA — AIEMS Unified Retrieval Assistant/i }),
    ).toBeInTheDocument();

    const input = screen.getByLabelText(/Ask AURA a question about AIEMS/i);
    await user.type(input, 'What courses are offered?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/AIEMS offers B\.E\., MBA, M\.Tech, and Diploma programs\./i),
      ).toBeInTheDocument();
    });

    // Expand sources and verify official link
    await user.click(screen.getByRole('button', { name: /1 Verified Source/i }));
    expect(screen.getByText('AIEMS Courses & Departments')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Official/i })).toHaveAttribute(
      'href',
      'https://aiems.edu.in/admissions/',
    );

    // Submit positive feedback
    await user.click(screen.getByRole('button', { name: /Helpful response/i }));
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/feedback',
      expect.objectContaining({ method: 'POST' }),
    );
  });

  it('shows a friendly error when backend is unreachable', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Network down'));

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /Ask AURA — AIEMS AI Assistant/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hostel fees?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByText(/Network down/i)).toBeInTheDocument();
    });
  });

  it('clears conversation history when clear button is clicked', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /Ask AURA — AIEMS AI Assistant/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hello AURA');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    expect(screen.getByText('Hello AURA')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Clear conversation/i }));
    expect(screen.queryByText('Hello AURA')).not.toBeInTheDocument();
    expect(screen.getByText(/AIEMS Unified Retrieval Assistant/i)).toBeInTheDocument();
  });
});
