
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET() {
  try {
    const projects = await prisma.project.findMany({
      include: {
        issues: {
          include: {
            assignee: true,
            labels: { include: { label: true } },
          },
        },
      },
      orderBy: { updatedAt: 'desc' },
    });

    const formatted = projects.map(p => {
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

    return NextResponse.json(formatted);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { name, key, description, color, deadline } = body;

    if (!name || !key) {
      return NextResponse.json({ error: 'Name and key are required' }, { status: 400 });
    }

    const project = await prisma.project.create({
      data: {
        name,
        key: key.toUpperCase(),
        description,
        color: color || '#6366f1',
        deadline: deadline ? new Date(deadline) : null,
      },
    });

    // Log activity
    await prisma.activityLog.create({
      data: {
        action: 'PROJECT_CREATED',
        description: `Created project ${name} (${key})`,
        projectId: project.id,
      },
    });

    return NextResponse.json(project, { status: 201 });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
