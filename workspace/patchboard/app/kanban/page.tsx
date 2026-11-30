
'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { Kanban as KanbanIcon, Clock, AlertCircle, CheckCircle2, ChevronRight, ChevronLeft, MoreHorizontal, User, Calendar } from 'lucide-react';

const COLUMNS = [
  { id: 'BACKLOG', name: 'Backlog', color: '#9ba1a6' },
  { id: 'TODO', name: 'Todo', color: '#3b82f6' },
  { id: 'IN_PROGRESS', name: 'In Progress', color: '#6366f1' },
  { id: 'IN_REVIEW', name: 'In Review', color: '#ec4899' },
  { id: 'DONE', name: 'Done', color: '#10b981' },
];

export default function KanbanPage() {
  const [issues, setIssues] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedProject, setSelectedProject] = useState('ALL');
  const [projects, setProjects] = useState<any[]>([]);

  const fetchKanbanData = useCallback(async () => {
    try {
      const [issuesRes, projRes] = await Promise.all([
        fetch('/api/issues'),
        fetch('/api/projects'),
      ]);
      const [issuesData, projData] = await Promise.all([
        issuesRes.json(),
        projRes.json(),
      ]);
      if (Array.isArray(issuesData)) setIssues(issuesData);
      if (Array.isArray(projData)) setProjects(projData);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchKanbanData();
  }, [fetchKanbanData]);

  const updateIssueStatus = async (issueId: string, newStatus: string) => {
    // Optimistic update
    setIssues(prev => prev.map(i => i.id === issueId ? { ...i, status: newStatus } : i));

    try {
      await fetch(`/api/issues/${issueId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      });
      fetchKanbanData();
    } catch (err) {
      console.error(err);
      fetchKanbanData();
    }
  };

  const filteredIssues = selectedProject === 'ALL' 
    ? issues 
    : issues.filter(i => i.projectId === selectedProject);

  if (loading) {
    return <div className="flex-1 flex items-center justify-center text-linear-muted text-sm">Loading Kanban board...</div>;
  }

  return (
    <div className="flex-1 overflow-hidden p-8 flex flex-col gap-6 max-w-[1600px] mx-auto w-full">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Kanban Board</h1>
          <p className="text-sm text-linear-muted mt-0.5">Drag and drop or update issue statuses in real time.</p>
        </div>

        <div className="flex items-center gap-3">
          <label className="text-xs text-linear-muted font-medium">Filter Project:</label>
          <select
            value={selectedProject}
            onChange={(e) => setSelectedProject(e.target.value)}
            className="bg-charcoal-800 border border-linear-border rounded-lg px-3 py-1.5 text-sm text-linear-text outline-none focus:border-indigo-500"
          >
            <option value="ALL">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex-1 grid grid-cols-5 gap-4 overflow-x-auto pb-4">
        {COLUMNS.map((col) => {
          const colIssues = filteredIssues.filter(i => i.status === col.id);
          return (
            <div key={col.id} className="flex flex-col bg-charcoal-800 border border-linear-border rounded-xl overflow-hidden min-w-[280px]">
              {/* Column Header */}
              <div className="flex items-center justify-between px-4 py-3 border-b border-linear-border bg-charcoal-900">
                <div className="flex items-center gap-2">
                  <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: col.color }} />
                  <span className="font-semibold text-sm text-white">{col.name}</span>
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-charcoal-800 text-linear-muted border border-linear-border">
                    {colIssues.length}
                  </span>
                </div>
              </div>

              {/* Column Cards */}
              <div className="flex-1 overflow-y-auto p-3 flex flex-col gap-3">
                {colIssues.map((issue) => (
                  <div
                    key={issue.id}
                    className="bg-charcoal-900 border border-linear-border rounded-lg p-3.5 flex flex-col gap-2.5 hover:border-charcoal-500 transition shadow-sm group"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono text-indigo-400 font-semibold">{issue.identifier}</span>
                      <span className="text-[10px] font-semibold uppercase px-2 py-0.5 rounded bg-charcoal-800 text-indigo-300 border border-linear-border">
                        {issue.priority}
                      </span>
                    </div>

                    <p className="text-sm font-medium text-white leading-snug">{issue.title}</p>

                    <div className="flex items-center justify-between pt-2 border-t border-linear-border text-xs text-linear-muted">
                      <span className="truncate max-w-[120px]">{issue.project?.name}</span>
                      
                      <div className="flex items-center gap-1">
                        {col.id !== 'BACKLOG' && (
                          <button
                            onClick={() => {
                              const currentIndex = COLUMNS.findIndex(c => c.id === col.id);
                              if (currentIndex > 0) updateIssueStatus(issue.id, COLUMNS[currentIndex - 1].id);
                            }}
                            className="p-1 rounded bg-charcoal-800 hover:bg-charcoal-700 text-linear-muted hover:text-white transition"
                            title="Move left"
                          >
                            <ChevronLeft size={14} />
                          </button>
                        )}
                        {col.id !== 'DONE' && (
                          <button
                            onClick={() => {
                              const currentIndex = COLUMNS.findIndex(c => c.id === col.id);
                              if (currentIndex < COLUMNS.length - 1) updateIssueStatus(issue.id, COLUMNS[currentIndex + 1].id);
                            }}
                            className="p-1 rounded bg-charcoal-800 hover:bg-charcoal-700 text-linear-muted hover:text-white transition"
                            title="Move right"
                          >
                            <ChevronRight size={14} />
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
