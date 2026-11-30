
import { NextRequest, NextResponse } from 'next/server';
import { prisma } from '@/lib/prisma';

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url);
    const q = searchParams.get('q') || '';

    if (!q.trim()) {
      return NextResponse.json({ projects: [], issues: [], comments: [], labels: [] });
    }

    const [projects, issues, comments, labels] = await Promise.all([
      prisma.project.findMany({
        where: {
          OR: [
            { name: { contains: q } },
            { description: { contains: q } },
            { key: { contains: q } },
          ],
        },
      }),
      prisma.issue.findMany({
        where: {
          OR: [
            { title: { contains: q } },
            { description: { contains: q } },
            { identifier: { contains: q } },
          ],
        },
        include: { project: true, assignee: true },
      }),
      prisma.comment.findMany({
        where: {
          content: { contains: q },
        },
        include: { issue: { include: { project: true } }, author: true },
      }),
      prisma.label.findMany({
        where: {
          name: { contains: q },
        },
      }),
    ]);

    return NextResponse.json({ projects, issues, comments, labels });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
