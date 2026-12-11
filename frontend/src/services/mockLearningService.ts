import {
  DEMO_USER,
  INITIAL_ADVISOR_HISTORY,
  INITIAL_ENROLMENTS,
  INITIAL_NOTES,
  INITIAL_PLAN_DRAFT,
  SAMPLE_COURSES,
} from '../data/mockData';
import type {
  AdvisorTurn,
  CourseDefinition,
  CourseEnrolment,
  DifficultyLevel,
  LearnerNote,
  LearningPlanDraft,
  TutorMessage,
  UserProfile,
} from '../types/learning';

function waitBrief(ms = 120): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

export class MockLearningService {
  async loginDemo(email: string, name?: string): Promise<UserProfile> {
    await waitBrief();
    return {
      ...DEMO_USER,
      email: email.trim() || DEMO_USER.email,
      name: (name ?? '').trim() || DEMO_USER.name,
      isDemoSession: true,
    };
  }

  async registerDemo(name: string, email: string): Promise<UserProfile> {
    await waitBrief();
    return {
      ...DEMO_USER,
      name: name.trim() || 'New Learner',
      email: email.trim(),
      isDemoSession: true,
    };
  }

  async fetchCourses(): Promise<CourseDefinition[]> {
    await waitBrief(80);
    return SAMPLE_COURSES;
  }

  async fetchEnrolments(): Promise<CourseEnrolment[]> {
    await waitBrief(80);
    return INITIAL_ENROLMENTS;
  }

  async fetchInitialNotes(): Promise<LearnerNote[]> {
    await waitBrief(60);
    return INITIAL_NOTES;
  }

  async fetchInitialAdvisorTurns(): Promise<AdvisorTurn[]> {
    return INITIAL_ADVISOR_HISTORY;
  }

  async generateMockLearningPlan(params: {
    goal: string;
    currentLevel: DifficultyLevel;
    dailyHours: number;
  }): Promise<{ reply: string; plan: LearningPlanDraft }> {
    await waitBrief(220);
    const cleanedGoal = params.goal.trim();
    const isDevOps = /devops|docker|kubernetes|cloud/i.test(cleanedGoal);
    const isTesting = /playwright|pytest|testing|qa/i.test(cleanedGoal);

    if (isDevOps) {
      return {
        reply:
          'Mock Advisor Analysis: Identified Linux shell, Git branching, Docker containers, CI/CD pipelines, and Kubernetes observability as your progression path. Review and customize the generated preview plan below.',
        plan: {
          ...INITIAL_PLAN_DRAFT,
          id: `plan-${Date.now()}`,
          goalStatement: cleanedGoal,
          currentLevel: params.currentLevel,
          targetOutcome: 'Production-ready DevOps & Cloud Automation Engineer',
          dailyStudyHours: params.dailyHours,
          estimatedTotalWeeks: Math.max(4, Math.round(50 / Math.max(params.dailyHours * 5, 1))),
          title: 'Personalised DevOps & Cloud Delivery Plan (Preview)',
          summary: `Tailored ${params.currentLevel}-entry DevOps roadmap at ${params.dailyHours} hrs/day covering Linux, containers, CI/CD, and cloud operations.`,
          prerequisitesIdentified: [
            'Basic command-line navigation & text editing',
            'Understanding HTTP request/response basics',
          ],
          modules: [
            {
              id: 'dev-p1',
              orderIndex: 1,
              title: 'Linux, Shell Scripting & Git Workflows',
              description: 'Master file permissions, process inspection, and Git pull requests.',
              durationHours: 10,
              topics: [
                {
                  id: 'dev-pt1',
                  title: 'Shell Essentials, Logs & Permissions',
                  estimatedMinutes: 60,
                  objectives: ['Inspect services and diagnose non-zero exit statuses'],
                },
              ],
            },
            {
              id: 'dev-p2',
              orderIndex: 2,
              title: 'Containers with Docker & Compose',
              description: 'Build reproducible images and multi-service local stacks.',
              durationHours: 14,
              topics: [
                {
                  id: 'dev-pt2',
                  title: 'Multi-Stage Dockerfiles & Networking',
                  estimatedMinutes: 75,
                  objectives: ['Package Python/Node apps securely with minimal layers'],
                },
              ],
            },
            {
              id: 'dev-p3',
              orderIndex: 3,
              title: 'CI/CD Pipelines, Kubernetes & Monitoring',
              description: 'Automate test gates, rolling deployments, and health alerts.',
              durationHours: 20,
              topics: [
                {
                  id: 'dev-pt3',
                  title: 'GitHub Actions & Deployment Verification',
                  estimatedMinutes: 80,
                  objectives: ['Enforce test gates prior to deployment'],
                },
              ],
            },
          ],
          status: 'draft_preview',
          provenance: 'ai_preview',
          updatedAt: 'Generated in Browser Memory (Not Yet Saved to Backend)',
        },
      };
    }

    if (isTesting) {
      return {
        reply:
          'Mock Advisor Analysis: Mapped your QA Automation objective to Python/TypeScript fundamentals, pytest/Playwright assertions, API contract verification, and CI execution.',
        plan: {
          ...INITIAL_PLAN_DRAFT,
          id: `plan-${Date.now()}`,
          goalStatement: cleanedGoal,
          currentLevel: params.currentLevel,
          targetOutcome: 'Full-Stack QA & Playwright Automation Engineer',
          dailyStudyHours: params.dailyHours,
          estimatedTotalWeeks: Math.max(3, Math.round(32 / Math.max(params.dailyHours * 5, 1))),
          title: 'Playwright & API Test Automation Plan (Preview)',
          summary: `Structured ${params.dailyHours} hrs/day automation track from web-first locators to CI regression suites.`,
          prerequisitesIdentified: ['Basic HTML DOM structure & HTTP status codes'],
          status: 'draft_preview',
          provenance: 'ai_preview',
          updatedAt: 'Generated in Browser Memory (Not Yet Saved to Backend)',
        },
      };
    }

    return {
      reply:
        'Mock Advisor Analysis: Based on your goal, I have structured a progressive Python track — starting with environment hygiene and scalar types, moving through collections and error handling, and ending with FastAPI + pytest projects. Open Plan Review to edit or reorder modules.',
      plan: {
        ...INITIAL_PLAN_DRAFT,
        id: `plan-${Date.now()}`,
        goalStatement: cleanedGoal,
        currentLevel: params.currentLevel,
        dailyStudyHours: params.dailyHours,
        estimatedTotalWeeks: Math.max(4, Math.round(40 / Math.max(params.dailyHours * 5, 1))),
        status: 'draft_preview',
        provenance: 'ai_preview',
        updatedAt: 'Generated in Browser Memory (Not Yet Saved to Backend)',
      },
    };
  }

  async generateTutorPreviewReply(params: {
    lessonTitle: string;
    question: string;
    preferredMode: string;
  }): Promise<TutorMessage> {
    await waitBrief(180);
    return {
      id: `tutor-${Date.now()}`,
      role: 'assistant',
      content:
        `[Frontend Mock Tutor — ${params.preferredMode}]\n\n` +
        `Grounded on "${params.lessonTitle}":\n` +
        `Regarding "${params.question.trim()}" — focus first on breaking the problem into explicit inputs, types, and expected outputs. ` +
        `When the FastAPI + Ollama/Cloud AI backend is connected in Phase 10, this panel will stream live contextual responses.`,
      timestampLabel: 'Just now',
      isMockPreview: true,
    };
  }
}
