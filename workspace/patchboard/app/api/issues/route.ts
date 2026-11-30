
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const projectId = searchParams.get('projectId');
    const status = searchParams.get('status');
    const priority = searchParams.get('priority');
    const search = searchParams.get('search');

    const where: any = {};
    if (projectId) where.projectId = projectId;
    if (status) where.status = status;
    if (priority) where.priority = priority;
    if (search) {
      where.OR = [
        { title: { contains: search } },
        { description: { contains: search } },
        { identifier: { contains: search } },
      ];
    }

    const issues = await prisma.issue.findMany({
      where,
      include: {
        project: true,
        assignee: true,
        labels: { include: { label: true } },
        comments: { include: { author: true } },
      },
      orderBy: { updatedAt: 'desc' },
    });

    return NextResponse.json(issues);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { title, description, status, priority, dueDate, projectId, assigneeId, labelIds } = body;

    if (!title || !projectId) {
      return NextResponse.json({ error: 'Title and projectId are required' }, { status: 400 });
    }

    // Get project to determine identifier
    const project = await prisma.project.findUnique({
      where: { id: projectId },
      include: { issues: true },
    });

    if (!project) {
      return NextResponse.json({ error: 'Project not found' }, { status: 404 });
    }

    const count = project.issues.length + 1;
    const identifier = `${project.key}-${count}`;

    const issue = await prisma.issue.create({
      data: {
        identifier,
        title,
        description,
        status: status || 'BACKLOG',
        priority: priority || 'MEDIUM',
        dueDate: dueDate ? new Date(dueDate) : null,
        projectId,
        assigneeId: assigneeId || null,
        labels: labelIds && labelIds.length > 0 ? {
          create: labelIds.map((labelId: string) => ({ labelId }))
        } : undefined,
      },
      include: {
        project: true,
        assignee: true,
        labels: { include: { label: true } },
      },
    });

    // Log activity
    await prisma.activityLog.create({
      data: {
        action: 'ISSUE_CREATED',
        description: `Created issue ${issue.identifier}: ${title}`,
        issueId: issue.id,
        projectId,
      },
    });

    return NextResponse.json(issue, { status: 201 });
  } catch (error: any) {
    console.error('Error creating issue:', error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
