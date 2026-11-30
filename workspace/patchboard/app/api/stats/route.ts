
import { NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET() {
  try {
    const [totalProjects, projects, allIssues, activities, labels, users] = await Promise.all([
      prisma.project.count(),
      prisma.project.findMany({
        include: {
          issues: true,
        },
      }),
      prisma.issue.findMany({
        include: {
          project: true,
          assignee: true,
          labels: { include: { label: true } },
        },
        orderBy: { updatedAt: 'desc' },
      }),
      prisma.activityLog.findMany({
        include: {
          actor: true,
          project: true,
          issue: true,
        },
        orderBy: { createdAt: 'desc' },
        take: 20,
      }),
      prisma.label.findMany(),
      prisma.user.findMany(),
    ]);

    const openIssues = allIssues.filter(i => i.status !== 'DONE').length;
    const completedIssues = allIssues.filter(i => i.status === 'DONE').length;
    
    const now = new Date();
    const overdueIssues = allIssues.filter(i => i.dueDate && new Date(i.dueDate) < now && i.status !== 'DONE').length;
    
    const recentlyUpdatedIssues = allIssues.slice(0, 5);

    // Calculate project progress
    const projectProgress = projects.map(p => {
      const total = p.issues.length;
      const done = p.issues.filter(i => i.status === 'DONE').length;
      const progress = total > 0 ? Math.round((done / total) * 100) : 0;
      return {
        ...p,
        totalIssues: total,
        completedIssues: done,
        progress,
      };
    });

    return NextResponse.json({
      metrics: {
        totalProjects,
        openIssues,
        completedIssues,
        overdueIssues,
      },
      recentlyUpdatedIssues,
      projectProgress,
      activities,
      labels,
      users,
    });
  } catch (error: any) {
    console.error('Error fetching stats:', error);
    return NextResponse.json({ error: error.message || 'Failed to fetch stats' }, { status: 500 });
  }
}
