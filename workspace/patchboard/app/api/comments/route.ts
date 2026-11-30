
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function POST(req: NextRequest) {
  try {
    const body = await req.json();
    const { content, issueId, authorId } = body;

    if (!content || !issueId || !authorId) {
      return NextResponse.json({ error: 'Missing required fields' }, { status: 400 });
    }

    const comment = await prisma.comment.create({
      data: {
        content,
        issueId,
        authorId,
      },
      include: {
        author: true,
      },
    });

    const issue = await prisma.issue.findUnique({ where: { id: issueId } });

    await prisma.activityLog.create({
      data: {
        action: 'COMMENT_ADDED',
        description: `Added comment on ${issue?.identifier || 'issue'}`,
        issueId,
        projectId: issue?.projectId,
        actorId: authorId,
      },
    });

    return NextResponse.json(comment, { status: 201 });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
