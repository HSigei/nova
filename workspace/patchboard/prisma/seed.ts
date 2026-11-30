
import { PrismaClient } from '@prisma/client';
const prisma = new PrismaClient();

async function seed() {
  const p1 = await prisma.project.create({
    data: { name: 'Nova AI Assistant', key: 'NOVA', description: 'Autonomous agent core and browser interface', color: '#6366f1' }
  });
  const p2 = await prisma.project.create({
    data: { name: 'Patchboard Linear Clone', key: 'PTCH', description: 'Issue tracking and project management system', color: '#10b981' }
  });

  await prisma.issue.createMany({
    data: [
      { identifier: 'NOVA-1', title: 'Implement autonomous browser navigation', description: 'Enable browser snapshot, click, and type automation', status: 'IN_PROGRESS', priority: 'URGENT', projectId: p1.id },
      { identifier: 'NOVA-2', title: 'Add skill library management', description: 'Save and recall repeatable workflows', status: 'DONE', priority: 'HIGH', projectId: p1.id },
      { identifier: 'PTCH-1', title: 'Design dark mode Kanban board', description: 'Linear-style dark UI with columns and status badges', status: 'IN_PROGRESS', priority: 'HIGH', projectId: p2.id },
      { identifier: 'PTCH-2', title: 'Add real-time search with CMD+K', description: 'Command palette modal for quick navigation', status: 'TODO', priority: 'MEDIUM', projectId: p2.id },
      { identifier: 'PTCH-3', title: 'Implement issue comments and activity log', description: 'Track updates and discussions on issues', status: 'BACKLOG', priority: 'LOW', projectId: p2.id },
    ]
  });
  console.log('Seeded successfully!');
}

seed().catch(console.error).finally(() => prisma.$disconnect());
