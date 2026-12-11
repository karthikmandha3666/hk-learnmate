export type DifficultyLevel = 'beginner' | 'intermediate' | 'advanced';

export type LessonStatus = 'not_started' | 'in_progress' | 'completed';

export type ProvenanceTag = 'mock_sample' | 'flm_reference' | 'ai_preview';

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role: 'learner' | 'course_admin' | 'platform_admin';
  dailyStudyMinutesTarget: number;
  preferredAiMode: 'local_ollama' | 'cloud_ai' | 'hybrid';
  preferredModel: string;
  ollamaEndpoint: string;
  isDemoSession: boolean;
}

export interface VideoResource {
  id: string;
  title: string;
  channelName: string;
  youtubeUrl: string;
  durationText: string;
  embeddingStatus: 'placeholder_preview' | 'embed_supported' | 'open_external_required';
  relevanceNote: string;
  isWatched: boolean;
}

export interface LessonCodeExample {
  title: string;
  language: string;
  code: string;
  expectedOutput: string;
  lineNotes: string[];
}

export interface LessonPracticeTask {
  title: string;
  instructions: string;
  starterCode: string;
  hint: string;
  expectedOutcome: string;
}

export interface Lesson {
  id: string;
  topicId: string;
  orderIndex: number;
  title: string;
  estimatedMinutes: number;
  prerequisites: string[];
  learningObjectives: string[];
  explanationParagraphs: string[];
  stepByStepPoints: string[];
  realWorldExample: string;
  codeExample?: LessonCodeExample;
  practiceActivity: LessonPracticeTask;
  commonMistakes: string[];
  takeaways: string[];
  videoResource: VideoResource;
  provenance: ProvenanceTag;
}

export interface CourseTopic {
  id: string;
  title: string;
  summary: string;
  lessons: Lesson[];
}

export interface CourseModule {
  id: string;
  orderIndex: number;
  title: string;
  description: string;
  estimatedHours: number;
  topics: CourseTopic[];
}

export interface CourseDefinition {
  id: string;
  slug: string;
  version: string;
  title: string;
  category: string;
  description: string;
  difficulty: DifficultyLevel;
  estimatedHours: number;
  learningOutcomes: string[];
  prerequisites: string[];
  sourceAttribution: string;
  provenance: ProvenanceTag;
  publicationStatus: 'sample_published' | 'draft_preview';
  modules: CourseModule[];
}

export interface CourseEnrolment {
  id: string;
  courseId: string;
  enrolledAt: string;
  lastAccessedAt: string;
  lastLessonId: string;
  completedLessonIds: string[];
  inProgressLessonIds: string[];
  watchedVideoIds: string[];
  completedPracticeIds: string[];
}

export interface LearningPlanTopicDraft {
  id: string;
  title: string;
  estimatedMinutes: number;
  objectives: string[];
}

export interface LearningPlanModuleDraft {
  id: string;
  orderIndex: number;
  title: string;
  description: string;
  durationHours: number;
  topics: LearningPlanTopicDraft[];
}

export interface LearningPlanDraft {
  id: string;
  goalStatement: string;
  currentLevel: DifficultyLevel;
  targetOutcome: string;
  dailyStudyHours: number;
  estimatedTotalWeeks: number;
  title: string;
  summary: string;
  prerequisitesIdentified: string[];
  modules: LearningPlanModuleDraft[];
  status: 'draft_preview' | 'locally_approved_preview';
  provenance: ProvenanceTag;
  updatedAt: string;
}

export interface AdvisorTurn {
  id: string;
  role: 'user' | 'advisor';
  content: string;
  createdAt: string;
  isMockPreview?: boolean;
}

export interface LearnerNote {
  id: string;
  courseId: string;
  lessonId?: string;
  title: string;
  content: string;
  tags: string[];
  isBookmarked: boolean;
  updatedAt: string;
}

export interface ActivityEvent {
  id: string;
  label: string;
  courseTitle: string;
  category: 'lesson' | 'practice' | 'note' | 'plan';
  timestampLabel: string;
}

export interface TutorMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestampLabel: string;
  isMockPreview: boolean;
}
