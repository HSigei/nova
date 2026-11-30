
'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Search, FolderKanban, CheckSquare, Sparkles, X, ArrowRight, CornerDownLeft } from 'lucide-react';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNewIssue: () => void;
  onNewProject: () => void;
}

export default function CommandPalette({ isOpen, onClose, onNewIssue, onNewProject }: CommandPaletteProps) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<{ projects: any[]; issues: any[]; comments: any[]; labels: any[] }>({
    projects: [],
    issues: [],
    comments: [],
    labels: [],
  });
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  useEffect(() => {
    if (!isOpen) return;
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`);
        const data = await res.json();
        setResults(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }, 200);

    return () => clearTimeout(timer);
  }, [query, isOpen]);

  if (!isOpen) return null;

  const handleSelect = (url: string) => {
    router.push(url);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-start justify-center pt-20 px-4 animate-fadeIn">
      <div 
        className="w-full max-w-2xl bg-charcoal-800 border border-linear-border rounded-xl shadow-2xl overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Search Input */}
        <div className="flex items-center px-4 py-3 border-b border-linear-border gap-3 bg-charcoal-900">
          <Search size={20} className="text-linear-muted" />
          <input
            type="text"
            placeholder="Type a command or search issues, projects..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            autoFocus
            className="flex-1 bg-transparent border-none outline-none text-linear-text text-base placeholder-linear-muted"
          />
          <button onClick={onClose} className="p-1 rounded text-linear-muted hover:text-white">
            <X size={18} />
          </button>
        </div>

        {/* Results List */}
        <div className="max-h-96 overflow-y-auto p-3 flex flex-col gap-4">
          {/* Quick Actions if query is empty */}
          {!query && (
            <div className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-linear-muted uppercase tracking-wider px-2 mb-1">Quick Actions</span>
              <button
                onClick={() => { onClose(); onNewIssue(); }}
                className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-charcoal-700 text-sm text-linear-text transition group"
              >
                <div className="flex items-center gap-2">
                  <CheckSquare size={16} className="text-indigo-400" />
                  <span>Create new issue</span>
                </div>
                <kbd className="px-1.5 py-0.5 text-[10px] bg-charcoal-900 text-linear-muted rounded border border-linear-border">C</kbd>
              </button>
              <button
                onClick={() => { onClose(); onNewProject(); }}
                className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-charcoal-700 text-sm text-linear-text transition group"
              >
                <div className="flex items-center gap-2">
                  <FolderKanban size={16} className="text-blue-400" />
                  <span>Create new project</span>
                </div>
                <kbd className="px-1.5 py-0.5 text-[10px] bg-charcoal-900 text-linear-muted rounded border border-linear-border">P</kbd>
              </button>
              <button
                onClick={() => handleSelect('/kanban')}
                className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-charcoal-700 text-sm text-linear-text transition group"
              >
                <div className="flex items-center gap-2">
                  <Sparkles size={16} className="text-emerald-400" />
                  <span>Go to Kanban Board</span>
                </div>
              </button>
            </div>
          )}

          {/* Projects Results */}
          {results.projects.length > 0 && (
            <div className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-linear-muted uppercase tracking-wider px-2 mb-1">Projects</span>
              {results.projects.map((proj) => (
                <button
                  key={proj.id}
                  onClick={() => handleSelect(`/projects/${proj.id}`)}
                  className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-charcoal-700 text-sm text-linear-text transition text-left"
                >
                  <div className="flex items-center gap-2">
                    <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: proj.color }} />
                    <span className="font-medium">{proj.name}</span>
                    <span className="text-xs text-linear-muted">({proj.key})</span>
                  </div>
                  <CornerDownLeft size={14} className="text-linear-muted" />
                </button>
              ))}
            </div>
          )}

          {/* Issues Results */}
          {results.issues.length > 0 && (
            <div className="flex flex-col gap-1">
              <span className="text-[11px] font-semibold text-linear-muted uppercase tracking-wider px-2 mb-1">Issues</span>
              {results.issues.map((issue) => (
                <button
                  key={issue.id}
                  onClick={() => handleSelect(`/issues`)}
                  className="flex items-center justify-between px-3 py-2 rounded-lg hover:bg-charcoal-700 text-sm text-linear-text transition text-left"
                >
                  <div className="flex items-center gap-2 truncate">
                    <span className="text-xs font-mono text-indigo-400 font-semibold">{issue.identifier}</span>
                    <span className="truncate">{issue.title}</span>
                  </div>
                  <span className="text-xs px-2 py-0.5 rounded bg-charcoal-900 text-linear-muted">{issue.status}</span>
                </button>
              ))}
            </div>
          )}

          {loading && <div className="text-center py-4 text-xs text-linear-muted">Searching...</div>}
          {!loading && query && results.projects.length === 0 && results.issues.length === 0 && results.comments.length === 0 && (
            <div className="text-center py-8 text-sm text-linear-muted">No results found for &ldquo;{query}&rdquo;</div>
          )}
        </div>

        {/* Footer */}
        <div className="px-4 py-2.5 bg-charcoal-900 border-t border-linear-border flex items-center justify-between text-xs text-linear-muted">
          <span>Navigate with arrows or click</span>
          <span>Press ESC to close</span>
        </div>
      </div>
    </div>
  );
}
