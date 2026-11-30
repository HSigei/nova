
'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { FolderKanban, Trash2, Calendar, CheckCircle2, Clock, AlertCircle, Plus, ArrowLeft } from 'lucide-react';
import Link from 'next/link';

export default function ProjectDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [project, setProject] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchProject = useCallback(async () => {
    try {
      const res = await fetch(`/api/projects/${params.id}`);
      if (res.ok) {
        const data = await res.json();
        setProject(data);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    fetchProject();
  }, [fetchProject]);

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this project? All associated issues will be deleted.')) return;
    try {
      const res = await fetch(`/api/projects/${params.id}`, { method: 'DELETE' });
      if (res.ok) {
        router.push('/projects');
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) {
    return <div className="flex-1 flex items-center justify-center text-linear-muted text-sm">Loading project...</div>;
  }

  if (!project) {
    return <div className="flex-1 flex items-center justify-center text-linear-muted text-sm">Project not found</div>;
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 flex flex-col gap-8 max-w-7xl mx-auto w-full">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link href="/projects" className="p-2 rounded-lg bg-charcoal-800 text-linear-muted hover:text-white transition border border-linear-border">
            <ArrowLeft size={18} />
          </Link>
          <div className="flex items-center gap-3">
            <div className="w-4 h-4 rounded-full" style={{ backgroundColor: project.color }} />
            <h1 className="text-2xl font-bold tracking-tight text-white">{project.name}</h1>
            <span className="text-xs font-mono px-2.5 py-1 rounded bg-charcoal-800 text-linear-muted border border-linear-border">{project.key}</span>
          </div>
        </div>

        <button
          onClick={handleDelete}
          className="flex items-center gap-2 px-3 py-2 rounded-lg bg-rose-500/10 text-rose-400 hover:bg-rose-500/20 border border-rose-500/20 transition text-sm font-medium"
        >
          <Trash2 size={16} />
          <span>Delete Project</span>
        </button>
      </div>

      <div className="bg-charcoal-800 border border-linear-border rounded-xl p-6 flex flex-col gap-4">
        <p className="text-sm text-linear-muted">{project.description || 'No description provided.'}</p>
        <div className="flex items-center gap-6 text-xs text-linear-muted pt-2 border-t border-linear-border">
          {project.deadline && (
            <span className="flex items-center gap-1.5">
              <Calendar size={14} className="text-indigo-400" />
              Deadline: {new Date(project.deadline).toLocaleDateString()}
            </span>
          )}
          <span>Created: {new Date(project.createdAt).toLocaleDateString()}</span>
          <span className="font-semibold text-white">{project.issues?.length || 0} Total Issues</span>
        </div>
      </div>

      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-semibold text-white">Project Issues</h3>
        </div>

        <div className="bg-charcoal-800 border border-linear-border rounded-xl overflow-hidden shadow-sm">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-linear-border bg-charcoal-900 text-xs font-semibold text-linear-muted uppercase tracking-wider">
                <th className="px-6 py-3">Identifier</th>
                <th className="px-6 py-3">Title</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3">Priority</th>
                <th className="px-6 py-3">Assignee</th>
                <th className="px-6 py-3">Due Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-linear-border text-sm">
              {project.issues?.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-linear-muted">No issues found in this project.</td>
                </tr>
              ) : (
                project.issues?.map((issue: any) => (
                  <tr key={issue.id} className="hover:bg-charcoal-700/50 transition">
                    <td className="px-6 py-4 font-mono text-xs text-indigo-400 font-semibold">{issue.identifier}</td>
                    <td className="px-6 py-4 font-medium text-white">{issue.title}</td>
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
    </div>
  );
}
