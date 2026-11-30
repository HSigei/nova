
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    const project = await prisma.project.findUnique({
      where: { id: params.id },
      include: {
        issues: {
          include: {
            assignee: true,
            labels: { include: { label: true } },
            comments: { include: { author: true } },
          },
          orderBy: { createdAt: 'desc' },
        },
      },
    });

    if (!project) {
      return NextResponse.json({ error: 'Project not found' }, { status: 404 });
    }

    return NextResponse.json(project);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function PUT(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    const body = await req.json();
    const { name, key, description, color, deadline } = body;

    const project = await prisma.project.update({
      where: { id: params.id },
      data: {
        name,
        key: key ? key.toUpperCase() : undefined,
        description,
        color,
        deadline: deadline ? new Date(deadline) : null,
      },
    });

    await prisma.activityLog.create({
      data: {
        action: 'PROJECT_UPDATED',
        description: `Updated project ${project.name}`,
        projectId: project.id,
      },
    });

    return NextResponse.json(project);
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function DELETE(req: NextRequest, { params }: { params: { id: string } }) {
  try {
    await prisma.project.delete({
      where: { id: params.id },
    });

    return NextResponse.json({ success: true });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
