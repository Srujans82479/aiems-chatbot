import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ChatWidget } from '@/components/chatbot/ChatWidget';

describe('ChatWidget', () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it('shows AURA title with full form, streams response, hides technical tags, and shows clean source links', async () => {
    const encoder = new TextEncoder();
    const sseChunks = [
      `data: ${JSON.stringify({
        type: 'meta',
        mode: 'retrieval_only',
        grounded: true,
        session_id: 'test-session',
        interaction_id: 42,
        related_questions: ['What is the fee for engineering?', 'What is the CSE intake?'],
        sources: [
          {
            title: 'AIEMS Courses & Departments',
            source_file: 'courses_and_departments.txt',
            source_url: 'https://aiems.edu.in/admissions/',
            category: 'Academics',
            excerpt: 'AIEMS offers B.E. programs in CSE, AIML, ISE, ECE, Mechanical, and Civil.',
            score: 0.87,
          },
          {
            title: 'AIEMS Courses & Departments',
            source_file: 'courses_and_departments.txt',
            source_url: 'https://aiems.edu.in/admissions/',
            category: 'Academics',
            excerpt: 'Duplicate chunk from the same official page.',
            score: 0.81,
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

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    expect(
      screen.getByRole('dialog', { name: /AURA — AIEMS Unified Retrieval Assistant/i }),
    ).toBeInTheDocument();
    expect(screen.getByText('AIEMS Unified Retrieval Assistant')).toBeInTheDocument();
    expect(screen.queryByText(/chunks/i)).not.toBeInTheDocument();

    const input = screen.getByLabelText(/Ask AURA a question about AIEMS/i);
    await user.type(input, 'What courses are offered?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/AIEMS offers B\.E\., MBA, M\.Tech, and Diploma programs\./i),
      ).toBeInTheDocument();
    });

    // Technical internal badges & filenames should be hidden from normal users
    expect(screen.queryByText(/RAG Retrieval/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Verified Source/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/courses_and_departments\.txt/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/87%/)).not.toBeInTheDocument();

    // Related questions should appear right after AURA's reply
    expect(screen.getByText(/Related questions/i)).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'What is the fee for engineering?' }),
    ).toBeInTheDocument();

    // Expand clean deduplicated source link
    await user.click(screen.getByRole('button', { name: /^Source$/i }));
    expect(screen.getByText('AIEMS Courses & Departments')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Official page/i })).toHaveAttribute(
      'href',
      'https://aiems.edu.in/admissions/',
    );

    // Chats should not be persisted in localStorage
    expect(window.localStorage.getItem('aiems_chat_messages_v1')).toBeNull();

    // Submit positive feedback
    await user.click(screen.getByRole('button', { name: /Helpful response/i }));
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/feedback',
      expect.objectContaining({ method: 'POST' }),
    );
  });

  it('starts fresh after a page refresh (does not load old chats from localStorage)', async () => {
    window.localStorage.setItem(
      'aiems_chat_messages_v1',
      JSON.stringify([
        {
          id: 'old-1',
          role: 'user',
          content: 'Old message from before refresh',
          timestamp: '2026-01-01T00:00:00Z',
        },
      ]),
    );
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 'ok' }), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    expect(screen.queryByText('Old message from before refresh')).not.toBeInTheDocument();
    expect(window.localStorage.getItem('aiems_chat_messages_v1')).toBeNull();
  });

  it('shows a clean friendly error without internal jargon when offline', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Network down'));

    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hostel fees?');
    await user.click(screen.getByRole('button', { name: /Send message/i }));

    await waitFor(() => {
      expect(screen.getByText(/couldn't get a response right now/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/FastAPI/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/port 8000/i)).not.toBeInTheDocument();
  });

  it('clears conversation history when clear button is clicked', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
    const user = userEvent.setup();
    render(<ChatWidget />);

    await user.click(screen.getByRole('button', { name: /^Ask AURA$/i }));
    await user.type(screen.getByLabelText(/Ask AURA a question about AIEMS/i), 'Hello AURA');
    await user.click(screen.getByRole('button', { name: /Send message/i }));
    expect(screen.getByText('Hello AURA')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Clear conversation/i }));
    expect(screen.queryByText('Hello AURA')).not.toBeInTheDocument();
    expect(screen.getByText(/Hi! I'm/i)).toBeInTheDocument();
  });
});
