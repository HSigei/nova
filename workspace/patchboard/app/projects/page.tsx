
'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { FolderKanban, Plus, Calendar, CheckCircle2, ArrowRight } from 'lucide-react';

export default function ProjectsPage() {
  const [projects, setProjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchProjects = async () => {
    try {
      const res = await fetch('/api/projects');
      const data = await res.json();
      if (Array.isArray(data)) setProjects(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []);

  if (loading) {
    return <div className="flex-1 flex items-center justify-center text-linear-muted text-sm">Loading projects...</div>;
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 flex flex-col gap-8 max-w-7xl mx-auto w-full">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Projects</h1>
          <p className="text-sm text-linear-muted mt-0.5">Manage your workspaces, deadlines, and project progress.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {projects.map((proj) => (
          <Link
            key={proj.id}
            href={`/projects/${proj.id}`}
            className="bg-charcoal-800 border border-linear-border rounded-xl p-6 flex flex-col gap-4 hover:border-charcoal-500 transition group shadow-sm"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-3.5 h-3.5 rounded-full" style={{ backgroundColor: proj.color }} />
                <h3 className="font-semibold text-white group-hover:text-indigo-400 transition">{proj.name}</h3>
              </div>
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-charcoal-900 text-linear-muted border border-linear-border">{proj.key}</span>
            </div>

            <p className="text-sm text-linear-muted line-clamp-2">{proj.description || 'No description provided.'}</p>

            <div className="flex flex-col gap-2 pt-2 border-t border-linear-border">
              <div className="flex items-center justify-between text-xs text-linear-muted">
                <span>Progress</span>
                <span className="font-semibold text-white">{proj.progress}%</span>
              </div>
              <div className="w-full bg-charcoal-900 h-2 rounded-full overflow-hidden">
                <div 
                  className="h-full rounded-full transition-all duration-500" 
                  style={{ width: `${proj.progress}%`, backgroundColor: proj.color }} 
                />
              </div>
            </div>

            <div className="flex items-center justify-between text-xs text-linear-muted pt-1">
              <span>{proj.completedIssues} / {proj.totalIssues} issues done</span>
              {proj.deadline && (
                <span className="flex items-center gap-1">
                  <Calendar size={13} />
                  {new Date(proj.deadline).toLocaleDateString()}
                </span>
              )}
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
