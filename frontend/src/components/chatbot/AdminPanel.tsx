import { useCallback, useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import {
  ArrowLeft,
  CheckCircle2,
  Eye,
  EyeOff,
  FileText,
  Globe,
  Lock,
  LogOut,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
} from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  adminLogin,
  deleteAdminDocument,
  listAdminDocuments,
  readAdminDocument,
  reindexAdminKnowledgeBase,
  saveAdminNote,
  syncOfficialWebsite,
  uploadAdminFile,
  type AdminDocument,
} from '@/services/chatApi';

const SESSION_TOKEN_KEY = 'aura_admin_token_v1';
const SESSION_USER_KEY = 'aura_admin_user_v1';

const CATEGORIES = [
  'College Information',
  'Academics',
  'Admissions',
  'Fees & Scholarships',
  'Hostel',
  'Library',
  'Transportation',
  'Placements',
  'Events & Circulars',
  'Contact',
  'General',
];

interface AdminPanelProps {
  onBackToChat: () => void;
  onKnowledgeUpdated: () => void;
}

type EditorState = {
  mode: 'create' | 'edit';
  filename?: string;
  title: string;
  category: string;
  source_url: string;
  content: string;
};

export function AdminPanel({ onBackToChat, onKnowledgeUpdated }: AdminPanelProps) {
  const [token, setToken] = useState<string | null>(() => {
    try {
      return window.sessionStorage.getItem(SESSION_TOKEN_KEY);
    } catch {
      return null;
    }
  });
  const [adminUser, setAdminUser] = useState<string | null>(() => {
    try {
      return window.sessionStorage.getItem(SESSION_USER_KEY);
    } catch {
      return null;
    }
  });

  // Login state
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  // Dashboard state
  const [docs, setDocs] = useState<AdminDocument[]>([]);
  const [editor, setEditor] = useState<EditorState | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const clearSession = useCallback(() => {
    setToken(null);
    setAdminUser(null);
    setDocs([]);
    setEditor(null);
    try {
      window.sessionStorage.removeItem(SESSION_TOKEN_KEY);
      window.sessionStorage.removeItem(SESSION_USER_KEY);
    } catch {
      // Ignore
    }
  }, []);

  const loadDocuments = useCallback(
    async (activeToken: string) => {
      setBusy(true);
      setError(null);
      try {
        const list = await listAdminDocuments(activeToken);
        setDocs(list);
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Could not load documents.';
        if (msg.toLowerCase().includes('log in') || msg.toLowerCase().includes('expired')) {
          clearSession();
        }
        setError(msg);
      } finally {
        setBusy(false);
      }
    },
    [clearSession],
  );

  useEffect(() => {
    if (token) {
      void loadDocuments(token);
    }
  }, [token, loadDocuments]);

  const showSuccess = (msg: string) => {
    setNotice(msg);
    setError(null);
    window.setTimeout(() => setNotice(null), 4000);
  };

  const handleLogin = async (e: FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !password) return;
    setBusy(true);
    setError(null);
    try {
      const result = await adminLogin(username.trim(), password);
      setToken(result.token);
      setAdminUser(result.username);
      setPassword('');
      try {
        window.sessionStorage.setItem(SESSION_TOKEN_KEY, result.token);
        window.sessionStorage.setItem(SESSION_USER_KEY, result.username);
      } catch {
        // Ignore
      }
      showSuccess(`Signed in as ${result.username}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleStartCreate = () => {
    setError(null);
    setEditor({
      mode: 'create',
      title: '',
      category: 'General',
      source_url: 'https://aiems.edu.in/',
      content: '',
    });
  };

  const handleStartEdit = async (filename: string) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const detail = await readAdminDocument(token, filename);
      if (!detail.editable) {
        setError('PDF files cannot be edited inline. Upload a new PDF to replace it.');
        return;
      }
      setEditor({
        mode: 'edit',
        filename: detail.filename,
        title: detail.title,
        category: detail.category,
        source_url: detail.source_url ?? '',
        content: detail.content,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open document.');
    } finally {
      setBusy(false);
    }
  };

  const handleSaveEditor = async (e: FormEvent) => {
    e.preventDefault();
    if (!token || !editor) return;
    setBusy(true);
    setError(null);
    try {
      const res = await saveAdminNote(
        token,
        {
          filename: editor.filename,
          title: editor.title.trim(),
          category: editor.category.trim() || 'General',
          source_url: editor.source_url.trim() || undefined,
          content: editor.content.trim(),
        },
        editor.mode === 'edit',
      );
      setEditor(null);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Saved & re-indexed (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save information.');
    } finally {
      setBusy(false);
    }
  };

  const handleUploadChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file || !token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await uploadAdminFile(token, file);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Uploaded ${file.name} (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleDelete = async (filename: string) => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await deleteAdminDocument(token, filename);
      setConfirmDelete(null);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Deleted ${filename} (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete document.');
    } finally {
      setBusy(false);
    }
  };

  const handleReindex = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await reindexAdminKnowledgeBase(token);
      await loadDocuments(token);
      onKnowledgeUpdated();
      showSuccess(
        `Re-indexed cleanly (${res.documents_indexed} docs, ${res.chunks_indexed} chunks).`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Re-index failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleSyncOfficialSite = async () => {
    if (!token) return;
    setBusy(true);
    setError(null);
    try {
      const res = await syncOfficialWebsite(token);
      await loadDocuments(token);
      onKnowledgeUpdated();
      if (res.pages_fetched === 0) {
        setError('Could not reach aiems.edu.in right now. Previous data was kept safely.');
      } else if (res.changed) {
        showSuccess(
          `Synced ${res.pages_fetched}/${res.pages_checked} pages & updated index (${res.documents_indexed} docs).`,
        );
      } else {
        showSuccess(
          `Official site already up to date (${res.pages_fetched}/${res.pages_checked} pages checked).`,
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Website sync failed.');
    } finally {
      setBusy(false);
    }
  };

  /* ── View 1: Friendly Admin Login ────────────────────────────────────────── */
  if (!token) {
    return (
      <div className="flex flex-1 flex-col justify-between overflow-y-auto bg-[#f7f9fc] p-4">
        <div className="space-y-4">
          <button
            type="button"
            onClick={onBackToChat}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#192f59] hover:text-[#f36b3b]"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Back to AURA Chat</span>
          </button>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="mb-3 flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#192f59] text-white">
                <Lock className="h-4 w-4" aria-hidden="true" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-[#192f59]">AURA Admin Login</h3>
                <p className="text-[11px] text-slate-500">
                  Update college info &amp; upload PDFs securely
                </p>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
              >
                {error}
              </div>
            )}

            <form onSubmit={(e) => void handleLogin(e)} className="space-y-3">
              <div>
                <label
                  htmlFor="aura-admin-user"
                  className="mb-1 block text-[11px] font-semibold text-slate-700"
                >
                  Admin Username
                </label>
                <input
                  id="aura-admin-user"
                  type="text"
                  autoComplete="username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 text-[13px] text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
                  required
                />
              </div>

              <div>
                <label
                  htmlFor="aura-admin-pass"
                  className="mb-1 block text-[11px] font-semibold text-slate-700"
                >
                  Admin Password
                </label>
                <div className="relative">
                  <input
                    id="aura-admin-pass"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter admin password"
                    className="h-9 w-full rounded-lg border border-slate-200 bg-slate-50 pr-9 pl-3 text-[13px] text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((prev) => !prev)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute top-1/2 right-2.5 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <Button type="submit" disabled={busy} className="w-full" variant="default">
                {busy ? 'Signing in...' : 'Sign In to Manage AURA'}
              </Button>
            </form>
          </div>
        </div>

        <p className="mt-4 text-center text-[10.5px] leading-relaxed text-slate-500">
          Credentials are verified strictly on the FastAPI backend via{' '}
          <code className="rounded bg-slate-200/70 px-1 py-0.5 text-[10px]">backend/.env</code>.
          Only authorized college staff should manage AURA&apos;s knowledge base.
        </p>
      </div>
    );
  }

  /* ── View 2: Inline Create / Edit Form ───────────────────────────────────── */
  if (editor) {
    return (
      <div className="flex flex-1 flex-col overflow-y-auto bg-[#f7f9fc] p-3.5">
        <button
          type="button"
          onClick={() => setEditor(null)}
          className="mb-2.5 inline-flex w-fit items-center gap-1.5 text-xs font-semibold text-[#192f59] hover:text-[#f36b3b]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to Documents</span>
        </button>

        <form
          onSubmit={(e) => void handleSaveEditor(e)}
          className="flex flex-1 flex-col gap-2.5 rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs"
        >
          <h3 className="text-sm font-bold text-[#192f59]">
            {editor.mode === 'edit' ? `Edit: ${editor.filename}` : 'Add New AIEMS Information'}
          </h3>

          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
              {error}
            </div>
          )}

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-700">Title</label>
            <input
              type="text"
              value={editor.title}
              onChange={(e) => setEditor({ ...editor, title: e.target.value })}
              placeholder="e.g. Updated Exam Schedule 2026"
              className="h-8.5 w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={2}
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">
                Category
              </label>
              <select
                value={editor.category}
                onChange={(e) => setEditor({ ...editor, category: e.target.value })}
                className="h-8.5 w-full rounded-lg border border-slate-200 bg-slate-50 px-2 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-semibold text-slate-700">
                Official URL
              </label>
              <input
                type="url"
                value={editor.source_url}
                onChange={(e) => setEditor({ ...editor, source_url: e.target.value })}
                placeholder="https://aiems.edu.in/..."
                className="h-8.5 w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-1 flex-col">
            <label className="mb-1 block text-[11px] font-semibold text-slate-700">
              Information Content (plain text)
            </label>
            <textarea
              value={editor.content}
              onChange={(e) => setEditor({ ...editor, content: e.target.value })}
              placeholder="Write verified AIEMS details here. AURA will automatically split, embed, and answer from this right after saving."
              className="min-h-[150px] flex-1 resize-y rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs leading-relaxed text-slate-900 focus:border-[#192f59] focus:bg-white focus:outline-none"
              required
              minLength={10}
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-1">
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setEditor(null)}
              disabled={busy}
            >
              Cancel
            </Button>
            <Button type="submit" variant="green" size="sm" disabled={busy}>
              {busy ? 'Saving & Indexing...' : 'Save & Re-index'}
            </Button>
          </div>
        </form>
      </div>
    );
  }

  /* ── View 3: Friendly Knowledge-Base Dashboard ───────────────────────────── */
  const totalChunks = docs.reduce((sum, d) => sum + d.chunk_count, 0);

  return (
    <div className="flex flex-1 flex-col overflow-hidden bg-[#f7f9fc]">
      {/* Top toolbar */}
      <div className="border-b border-slate-200 bg-white px-3.5 py-2.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onBackToChat}
              className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] font-semibold text-[#192f59] hover:bg-slate-100"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Chat</span>
            </button>
            <span className="text-[11px] text-slate-400">|</span>
            <span className="text-[11px] font-semibold text-[#192f59]">
              {docs.length} docs · {totalChunks} chunks
            </span>
          </div>
          <button
            type="button"
            onClick={clearSession}
            title={`Log out (${adminUser ?? 'admin'})`}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-slate-600 hover:bg-red-50 hover:text-red-700"
          >
            <LogOut className="h-3 w-3" />
            <span>Logout</span>
          </button>
        </div>

        {/* Action buttons */}
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          <Button type="button" size="sm" variant="default" onClick={handleStartCreate} disabled={busy}>
            <Plus className="h-3.5 w-3.5" />
            Add Info
          </Button>
          <Button
            type="button"
            size="sm"
            variant="orange"
            onClick={() => fileInputRef.current?.click()}
            disabled={busy}
          >
            <Upload className="h-3.5 w-3.5" />
            Upload PDF/TXT
          </Button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt"
            onChange={(e) => void handleUploadChange(e)}
            className="hidden"
          />
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => void handleReindex()}
            disabled={busy}
            title="Rebuild FAISS index"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busy ? 'animate-spin' : ''}`} />
            Re-index
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => void handleSyncOfficialSite()}
            disabled={busy}
            title="Fetch latest public pages from aiems.edu.in"
          >
            <Globe className="h-3.5 w-3.5" />
            Sync Site
          </Button>
        </div>
      </div>

      {/* Status banners */}
      <div className="space-y-2 px-3.5 pt-2.5">
        {notice && (
          <div className="flex items-center gap-1.5 rounded-lg border border-[#3db166]/30 bg-[#eaf7ef] px-2.5 py-1.5 text-[11px] font-medium text-[#0f6b32]">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
            <span>{notice}</span>
          </div>
        )}
        {error && (
          <div
            role="alert"
            className="rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-[11px] text-red-700"
          >
            {error}
          </div>
        )}
      </div>

      {/* Document cards */}
      <div className="flex-1 space-y-2 overflow-y-auto px-3.5 py-2.5">
        {docs.length === 0 && !busy ? (
          <p className="py-8 text-center text-xs text-slate-500">
            No knowledge-base documents yet. Click <strong>Add Info</strong> or{' '}
            <strong>Upload PDF/TXT</strong>.
          </p>
        ) : (
          docs.map((doc) => (
            <div
              key={doc.filename}
              className="rounded-xl border border-slate-200 bg-white p-2.5 shadow-2xs"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <FileText className="h-3.5 w-3.5 shrink-0 text-[#192f59]" />
                    <p className="truncate text-xs font-semibold text-[#192f59]">{doc.title}</p>
                  </div>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <Badge variant="default" className="px-1.5 py-0 text-[10px]">
                      {doc.category}
                    </Badge>
                    <span className="text-[10px] text-slate-500">
                      {doc.filename} · {doc.chunk_count} chunks
                    </span>
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1">
                  {doc.filename.endsWith('.txt') && (
                    <button
                      type="button"
                      onClick={() => void handleStartEdit(doc.filename)}
                      disabled={busy}
                      aria-label={`Edit ${doc.title}`}
                      className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-[#192f59]"
                    >
                      <Pencil className="h-3.5 w-3.5" />
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() =>
                      setConfirmDelete((prev) => (prev === doc.filename ? null : doc.filename))
                    }
                    disabled={busy}
                    aria-label={`Delete ${doc.title}`}
                    className="rounded-md p-1.5 text-slate-500 hover:bg-red-50 hover:text-red-700"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {confirmDelete === doc.filename && (
                <div className="mt-2 flex items-center justify-between gap-2 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-[11px]">
                  <span className="text-red-800">Delete &amp; re-index?</span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setConfirmDelete(null)}
                      className="font-medium text-slate-600 hover:text-slate-900"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDelete(doc.filename)}
                      className="rounded bg-red-600 px-2 py-0.5 font-semibold text-white hover:bg-red-700"
                    >
                      Delete
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
