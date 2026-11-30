
'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { CheckSquare, Search, Filter, Calendar, User } from 'lucide-react';

export default function IssuesPage() {
  const [issues, setIssues] = useState<any[]>([]);
  const [projects, setProjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [projectFilter, setProjectFilter] = useState('');

  const fetchIssues = useCallback(async () => {
    try {
      let url = '/api/issues?';
      if (search) url += `search=${encodeURIComponent(search)}&`;
      if (statusFilter) url += `status=${statusFilter}&`;
      if (priorityFilter) url += `priority=${priorityFilter}&`;
      if (projectFilter) url += `projectId=${projectFilter}&`;

      const [issuesRes, projRes] = await Promise.all([
        fetch(url),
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
  }, [search, statusFilter, priorityFilter, projectFilter]);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchIssues();
    }, 200);
    return () => clearTimeout(timer);
  }, [fetchIssues]);

  return (
    <div className="flex-1 overflow-y-auto p-8 flex flex-col gap-6 max-w-7xl mx-auto w-full">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Issues</h1>
          <p className="text-sm text-linear-muted mt-0.5">Comprehensive list of all issues across projects.</p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 bg-charcoal-800 border border-linear-border rounded-xl p-4">
        <div className="flex-1 min-w-[240px] flex items-center gap-2 px-3 py-2 bg-charcoal-900 border border-linear-border rounded-lg">
          <Search size={16} className="text-linear-muted" />
          <input
            type="text"
            placeholder="Search issues..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="flex-1 bg-transparent border-none outline-none text-sm text-linear-text placeholder-linear-muted"
          />
        </div>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
        >
          <option value="">All Statuses</option>
          <option value="BACKLOG">Backlog</option>
          <option value="TODO">Todo</option>
          <option value="IN_PROGRESS">In Progress</option>
          <option value="IN_REVIEW">In Review</option>
          <option value="DONE">Done</option>
        </select>

        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
        >
          <option value="">All Priorities</option>
          <option value="URGENT">Urgent</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>

        <select
          value={projectFilter}
          onChange={(e) => setProjectFilter(e.target.value)}
          className="bg-charcoal-900 border border-linear-border rounded-lg px-3 py-2 text-sm text-linear-text outline-none focus:border-indigo-500"
        >
          <option value="">All Projects</option>
          {projects.map(p => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      </div>

      {/* Issues Table */}
      <div className="bg-charcoal-800 border border-linear-border rounded-xl overflow-hidden shadow-sm">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-linear-border bg-charcoal-900 text-xs font-semibold text-linear-muted uppercase tracking-wider">
              <th className="px-6 py-3">Identifier</th>
              <th className="px-6 py-3">Title</th>
              <th className="px-6 py-3">Project</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3">Priority</th>
              <th className="px-6 py-3">Assignee</th>
              <th className="px-6 py-3">Due Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-linear-border text-sm">
            {issues.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-6 py-8 text-center text-linear-muted">No issues found matching criteria.</td>
              </tr>
            ) : (
              issues.map((issue) => (
                <tr key={issue.id} className="hover:bg-charcoal-700/50 transition">
                  <td className="px-6 py-4 font-mono text-xs text-indigo-400 font-semibold">{issue.identifier}</td>
                  <td className="px-6 py-4 font-medium text-white">{issue.title}</td>
                  <td className="px-6 py-4 text-linear-muted">{issue.project?.name}</td>
                  <td className="px-6 py-4">
                    <span className="text-xs px-2.5 py-1 rounded bg-charcoal-900 border border-linear-border text-linear-muted">{issue.status}</span>
                  </td>
                  <td className="px-6 py-4">
                    <span className="text-xs font-semibold uppercase text-indigo-300">{issue.priority}</span>
                  </td>
                  <td className="px-6 py-4 text-linear-muted">{issue.assignee?.name || 'Unassigned'}</td>
                  <td className="px-6 py-4 text-linear-muted">{issue.dueDate ? new Date(issue.dueDate).toLocaleDateString() : 'No date'}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
