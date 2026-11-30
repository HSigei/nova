
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    const issue = await prisma.issue.findUnique({
      where: { id: params.id },
      include: {
        project: true,
        assignee: true,
        labels: { include: { label: true } },
        comments: { include: { author: true }, orderBy: { createdAt: 'desc' } },
        activities: { include: { actor: true }, orderBy: { createdAt: 'desc' } },
      },
    });

    if (!issue) {
      return NextResponse.json({ error: 'Issue not found' }, { status: 404 });
    }

    return NextResponse.json(issue);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function PUT(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    const body = await req.json();
    const { title, description, status, priority, dueDate, assigneeId, labelIds } = body;

    const existingIssue = await prisma.issue.findUnique({
      where: { id: params.id },
      include: { labels: true },
    });

    if (!existingIssue) {
      return NextResponse.json({ error: 'Issue not found' }, { status: 404 });
    }

    // Update labels if provided
    if (labelIds !== undefined) {
      await prisma.issueIssueLabel.deleteMany({ where: { issueId: params.id } });
    }

    const issue = await prisma.issue.update({
      where: { id: params.id },
      data: {
        title,
        description,
        status,
        priority,
        dueDate: dueDate !== undefined ? (dueDate ? new Date(dueDate) : null) : undefined,
        assigneeId: assigneeId !== undefined ? assigneeId : undefined,
        labels: labelIds !== undefined && labelIds.length > 0 ? {
          create: labelIds.map((labelId: string) => ({ labelId }))
        } : undefined,
      },
      include: {
        project: true,
        assignee: true,
        labels: { include: { label: true } },
      },
    });

    // Log activities for specific changes
    if (status && status !== existingIssue.status) {
      await prisma.activityLog.create({
        data: {
          action: 'STATUS_CHANGED',
          description: `Changed status of ${issue.identifier} from ${existingIssue.status} to ${status}`,
          issueId: issue.id,
          projectId: issue.projectId,
        },
      });
    }

    if (priority && priority !== existingIssue.priority) {
      await prisma.activityLog.create({
        data: {
          action: 'PRIORITY_CHANGED',
          description: `Changed priority of ${issue.identifier} from ${existingIssue.priority} to ${priority}`,
          issueId: issue.id,
          projectId: issue.projectId,
        },
      });
    }

    if ((title && title !== existingIssue.title) || (description !== undefined && description !== existingIssue.description)) {
      await prisma.activityLog.create({
        data: {
          action: 'ISSUE_UPDATED',
          description: `Updated issue ${issue.identifier}: ${issue.title}`,
          issueId: issue.id,
          projectId: issue.projectId,
        },
      });
    }

    return NextResponse.json(issue);
  } catch (error: any) {
    console.error('Error updating issue:', error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function DELETE(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    await prisma.issue.delete({
      where: { id: params.id },
    });

    return NextResponse.json({ success: true });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
