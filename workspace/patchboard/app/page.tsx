
'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';
import { 
  FolderKanban, 
  CheckCircle2, 
  Clock, 
  AlertCircle, 
  ArrowUpRight, 
  Activity, 
  TrendingUp,
  Plus
} from 'lucide-react';

export default function DashboardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchStats = async () => {
    try {
      const res = await fetch('/api/stats');
      const json = await res.json();
      setData(json);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (loading) {
    return <div className="flex-1 flex items-center justify-center text-linear-muted text-sm">Loading dashboard...</div>;
  }

  const { metrics, recentlyUpdatedIssues, projectProgress, activities } = data || {};

  return (
    <div className="flex-1 overflow-y-auto p-8 flex flex-col gap-8 max-w-7xl mx-auto w-full">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">Dashboard</h1>
          <p className="text-sm text-linear-muted mt-0.5">Overview of your projects, issues, and team activity.</p>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-charcoal-800 border border-linear-border rounded-xl p-5 flex flex-col gap-2 shadow-sm">
          <div className="flex items-center justify-between text-linear-muted">
            <span className="text-xs font-semibold uppercase tracking-wider">Total Projects</span>
            <FolderKanban size={18} className="text-indigo-400" />
          </div>
          <div className="text-3xl font-bold text-white">{metrics?.totalProjects || 0}</div>
          <span className="text-xs text-linear-muted">Active workspaces</span>
        </div>

        <div className="bg-charcoal-800 border border-linear-border rounded-xl p-5 flex flex-col gap-2 shadow-sm">
          <div className="flex items-center justify-between text-linear-muted">
            <span className="text-xs font-semibold uppercase tracking-wider">Open Issues</span>
            <Clock size={18} className="text-blue-400" />
          </div>
          <div className="text-3xl font-bold text-white">{metrics?.openIssues || 0}</div>
          <span className="text-xs text-linear-muted">Pending completion</span>
        </div>

        <div className="bg-charcoal-800 border border-linear-border rounded-xl p-5 flex flex-col gap-2 shadow-sm">
          <div className="flex items-center justify-between text-linear-muted">
            <span className="text-xs font-semibold uppercase tracking-wider">Completed</span>
            <CheckCircle2 size={18} className="text-emerald-400" />
          </div>
          <div className="text-3xl font-bold text-white">{metrics?.completedIssues || 0}</div>
          <span className="text-xs text-emerald-400 font-medium">Successfully resolved</span>
        </div>

        <div className="bg-charcoal-800 border border-linear-border rounded-xl p-5 flex flex-col gap-2 shadow-sm">
          <div className="flex items-center justify-between text-linear-muted">
            <span className="text-xs font-semibold uppercase tracking-wider">Overdue Issues</span>
            <AlertCircle size={18} className="text-rose-400" />
          </div>
          <div className="text-3xl font-bold text-rose-400">{metrics?.overdueIssues || 0}</div>
          <span className="text-xs text-linear-muted">Needs immediate attention</span>
        </div>
      </div>

      {/* Main Grid: Project Progress & Recently Updated Issues */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Project Progress */}
        <div className="lg:col-span-2 bg-charcoal-800 border border-linear-border rounded-xl p-6 flex flex-col gap-5">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-white flex items-center gap-2">
              <TrendingUp size={18} className="text-indigo-400" />
              Project Progress
            </h3>
            <Link href="/projects" className="text-xs font-medium text-indigo-400 hover:text-indigo-300 transition">
              View all
            </Link>
          </div>

          <div className="flex flex-col gap-4">
            {projectProgress?.map((proj: any) => (
              <div key={proj.id} className="flex flex-col gap-2 p-3 rounded-lg bg-charcoal-900 border border-linear-border">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: proj.color }} />
                    <Link href={`/projects/${proj.id}`} className="font-medium text-sm text-white hover:underline">
                      {proj.name}
                    </Link>
                    <span className="text-xs text-linear-muted font-mono">({proj.key})</span>
                  </div>
                  <span className="text-xs font-semibold text-linear-text">{proj.progress}%</span>
                </div>

                <div className="w-full bg-charcoal-700 h-2 rounded-full overflow-hidden">
                  <div 
                    className="h-full rounded-full transition-all duration-500" 
                    style={{ width: `${proj.progress}%`, backgroundColor: proj.color }} 
                  />
                </div>

                <div className="flex items-center justify-between text-[11px] text-linear-muted pt-1">
                  <span>{proj.completedIssues} of {proj.totalIssues} issues completed</span>
                  {proj.deadline && <span>Due: {new Date(proj.deadline).toLocaleDateString()}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recently Updated Issues */}
        <div className="bg-charcoal-800 border border-linear-border rounded-xl p-6 flex flex-col gap-5">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-white flex items-center gap-2">
              <Clock size={18} className="text-blue-400" />
              Recent Issues
            </h3>
            <Link href="/issues" className="text-xs font-medium text-indigo-400 hover:text-indigo-300 transition">
              View all
            </Link>
          </div>

          <div className="flex flex-col gap-3">
            {recentlyUpdatedIssues?.map((issue: any) => (
              <div key={issue.id} className="p-3 rounded-lg bg-charcoal-900 border border-linear-border flex flex-col gap-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono text-indigo-400 font-semibold">{issue.identifier}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded bg-charcoal-700 text-linear-muted">{issue.status}</span>
                </div>
                <p className="text-sm font-medium text-white truncate">{issue.title}</p>
                <div className="flex items-center justify-between text-[11px] text-linear-muted">
                  <span>{issue.project?.name}</span>
                  <span className="uppercase font-semibold text-[10px] text-indigo-300">{issue.priority}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Activity Feed */}
      <div className="bg-charcoal-800 border border-linear-border rounded-xl p-6 flex flex-col gap-5">
        <h3 className="font-semibold text-white flex items-center gap-2">
          <Activity size={18} className="text-emerald-400" />
          Activity Feed
        </h3>

        <div className="flex flex-col gap-3">
          {activities?.map((act: any) => (
            <div key={act.id} className="flex items-start gap-3 p-3 rounded-lg bg-charcoal-900 border border-linear-border">
              <div className="w-2 h-2 rounded-full bg-indigo-500 mt-2 flex-shrink-0" />
              <div className="flex-1 flex flex-col">
                <span className="text-sm text-white font-medium">{act.description}</span>
                <span className="text-[11px] text-linear-muted mt-0.5">
                  {new Date(act.createdAt).toLocaleString()} {act.actor?.name ? `• ${act.actor.name}` : ''}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
