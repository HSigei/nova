
import { PrismaClient } from '@prisma/client';

const prisma = new PrismaClient();

async function runTests() {
  console.log('=== STARTING PATCHBOARD AUTOMATED TESTS ===');
  let passed = 0;
  let failed = 0;

  async function test(name: string, fn: () => Promise<void>) {
    try {
      await fn();
      console.log(`✅ PASS: ${name}`);
      passed++;
    } catch (err: any) {
      console.error(`❌ FAIL: ${name} ->`, err.message || err);
      failed++;
    }
  }

  // Test 1: Project creation
  let testProjectId = '';
  await test('1. Project creation', async () => {
    const proj = await prisma.project.create({
      data: {
        name: 'Test Benchmark Project',
        key: 'TST',
        description: 'Automated test workspace',
        color: '#10b981',
      },
    });
    if (!proj.id || proj.key !== 'TST') throw new Error('Project creation failed');
    testProjectId = proj.id;
  });

  // Test 3: Issue creation
  let testIssueId = '';
  await test('3. Issue creation', async () => {
    const issue = await prisma.issue.create({
      data: {
        identifier: 'TST-1',
        title: 'Write automated benchmark tests',
        description: 'Verify backend robustness',
        status: 'BACKLOG',
        priority: 'HIGH',
        projectId: testProjectId,
      },
    });
    if (!issue.id || issue.identifier !== 'TST-1') throw new Error('Issue creation failed');
    testIssueId = issue.id;
  });

  // Test 4: Issue status updates
  await test('4. Issue status updates', async () => {
    const updated = await prisma.issue.update({
      where: { id: testIssueId },
      data: { status: 'IN_PROGRESS' },
    });
    if (updated.status !== 'IN_PROGRESS') throw new Error('Status update failed');
  });

  // Test 5: Priority changes
  await test('5. Priority changes', async () => {
    const updated = await prisma.issue.update({
      where: { id: testIssueId },
      data: { priority: 'URGENT' },
    });
    if (updated.priority !== 'URGENT') throw new Error('Priority change failed');
  });

  // Test 6: Comment creation
  await test('6. Comment creation', async () => {
    const user = await prisma.user.findFirst();
    if (!user) throw new Error('No user found for comment test');

    const comment = await prisma.comment.create({
      data: {
        content: 'This is an automated test comment.',
        issueId: testIssueId,
        authorId: user.id,
      },
    });
    if (!comment.id || comment.content !== 'This is an automated test comment.') throw new Error('Comment creation failed');
  });

  // Test 7: Search functionality
  await test('7. Search functionality', async () => {
    const issues = await prisma.issue.findMany({
      where: {
        OR: [
          { title: { contains: 'benchmark' } },
          { identifier: { contains: 'TST' } },
        ],
      },
    });
    if (issues.length === 0) throw new Error('Search failed to find test issue');
  });

  // Test 8: Database persistence
  await test('8. Database persistence', async () => {
    const fetched = await prisma.issue.findUnique({ where: { id: testIssueId } });
    if (!fetched || fetched.status !== 'IN_PROGRESS') throw new Error('Database persistence check failed');
  });

  // Test 9: Invalid input handling
  await test('9. Invalid input handling', async () => {
    let errorCaught = false;
    try {
      await prisma.issue.create({
        data: {
          title: '', // Invalid empty title
          identifier: 'FAIL-1',
          projectId: 'non-existent-project',
        },
      });
    } catch (err) {
      errorCaught = true;
    }
    if (!errorCaught) throw new Error('Should have thrown error on invalid foreign key / input');
  });

  // Test 10: Concurrent updates
  await test('10. Concurrent updates', async () => {
    await Promise.all([
      prisma.issue.update({ where: { id: testIssueId }, data: { title: 'Concurrent Title 1' } }),
      prisma.issue.update({ where: { id: testIssueId }, data: { title: 'Concurrent Title 2' } }),
    ]);
    const final = await prisma.issue.findUnique({ where: { id: testIssueId } });
    if (!final || !final.title.startsWith('Concurrent')) throw new Error('Concurrent updates failed');
  });

  // Test 2: Project deletion (cleanup)
  await test('2. Project deletion', async () => {
    await prisma.project.delete({ where: { id: testProjectId } });
    const check = await prisma.project.findUnique({ where: { id: testProjectId } });
    if (check) throw new Error('Project deletion failed');
  });

  console.log('========================================');
  console.log(`RESULTS: Passed: ${passed}, Failed: ${failed}`);
  console.log('========================================');

  await prisma.$disconnect();
  if (failed > 0) process.exit(1);
}

runTests();
