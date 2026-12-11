import { env } from '../config/env';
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
import { apiClient, ApiError } from './apiClient';
import { MockLearningService } from './mockLearningService';

export interface LearningServiceAdapter {
  readonly isMockMode: boolean;
  login(email: string, password: string): Promise<UserProfile>;
  register(name: string, email: string, password: string): Promise<UserProfile>;
  listCourses(): Promise<CourseDefinition[]>;
  listEnrolments(): Promise<CourseEnrolment[]>;
  listNotes(): Promise<LearnerNote[]>;
  listAdvisorHistory(): Promise<AdvisorTurn[]>;
  generateLearningPlan(params: {
    goal: string;
    currentLevel: DifficultyLevel;
    dailyHours: number;
  }): Promise<{ reply: string; plan: LearningPlanDraft }>;
  askTutor(params: {
    lessonId: string;
    lessonTitle: string;
    question: string;
    preferredMode: string;
  }): Promise<TutorMessage>;
}

class HybridLearningService implements LearningServiceAdapter {
  private readonly mock = new MockLearningService();

  get isMockMode(): boolean {
    return env.useMockData;
  }

  async login(email: string, password: string): Promise<UserProfile> {
    if (!env.useMockData) {
      return apiClient.post<UserProfile>('/auth/login', { email, password });
    }
    if (!email.includes('@') || password.length < 6) {
      throw new ApiError('Enter a valid email and at least 6 characters.', 422, 'VALIDATION');
    }
    return this.mock.loginDemo(email);
  }

  async register(name: string, email: string, password: string): Promise<UserProfile> {
    if (!env.useMockData) {
      return apiClient.post<UserProfile>('/auth/register', { name, email, password });
    }
    if (name.trim().length < 2 || !email.includes('@') || password.length < 8) {
      throw new ApiError(
        'Provide your full name, a valid email, and a password of at least 8 characters.',
        422,
        'VALIDATION'
      );
    }
    return this.mock.registerDemo(name, email);
  }

  async listCourses(): Promise<CourseDefinition[]> {
    if (!env.useMockData) {
      return apiClient.get<CourseDefinition[]>('/library');
    }
    return this.mock.fetchCourses();
  }

  async listEnrolments(): Promise<CourseEnrolment[]> {
    if (!env.useMockData) {
      return apiClient.get<CourseEnrolment[]>('/enrolments/my-learning');
    }
    return this.mock.fetchEnrolments();
  }

  async listNotes(): Promise<LearnerNote[]> {
    if (!env.useMockData) {
      return apiClient.get<LearnerNote[]>('/notes');
    }
    return this.mock.fetchInitialNotes();
  }

  async listAdvisorHistory(): Promise<AdvisorTurn[]> {
    return this.mock.fetchInitialAdvisorTurns();
  }

  async generateLearningPlan(params: {
    goal: string;
    currentLevel: DifficultyLevel;
    dailyHours: number;
  }): Promise<{ reply: string; plan: LearningPlanDraft }> {
    if (!env.useMockData) {
      return apiClient.post<{ reply: string; plan: LearningPlanDraft }>('/advisor/plans/generate', params);
    }
    return this.mock.generateMockLearningPlan(params);
  }

  async askTutor(params: {
    lessonId: string;
    lessonTitle: string;
    question: string;
    preferredMode: string;
  }): Promise<TutorMessage> {
    if (!env.useMockData) {
      return apiClient.post<TutorMessage>('/tutor/messages', params);
    }
    return this.mock.generateTutorPreviewReply(params);
  }
}

export const learningService: LearningServiceAdapter = new HybridLearningService();
