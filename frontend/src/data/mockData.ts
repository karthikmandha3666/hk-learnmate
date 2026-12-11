import type {
  ActivityEvent,
  AdvisorTurn,
  CourseDefinition,
  CourseEnrolment,
  LearnerNote,
  LearningPlanDraft,
  UserProfile,
} from '../types/learning';

export const DEMO_USER: UserProfile = {
  id: 'demo-user-01',
  name: 'Karthik M.',
  email: 'learner@example.local',
  role: 'learner',
  dailyStudyMinutesTarget: 90,
  preferredAiMode: 'local_ollama',
  preferredModel: 'qwen2.5:1.5b',
  ollamaEndpoint: 'http://localhost:11434',
  isDemoSession: true,
};

export const SAMPLE_COURSES: CourseDefinition[] = [
  {
    id: 'course-python-dev',
    slug: 'complete-python-development',
    version: '1.0.0-sample',
    title: 'Complete Python Development',
    category: 'Software Engineering',
    description:
      'Step-by-step Python mastery from first principles and data structures to testing, APIs, and production project structure.',
    difficulty: 'beginner',
    estimatedHours: 36,
    learningOutcomes: [
      'Write clean, type-annotated Python scripts and modular packages.',
      'Manipulate lists, tuples, dictionaries, sets, and CSV/JSON datasets confidently.',
      'Build automated tests with pytest and handle runtime errors cleanly.',
    ],
    prerequisites: ['Basic familiarity with using a terminal or code editor'],
    sourceAttribution: 'HK LearnMate Sample Curriculum (Frontend Preview)',
    provenance: 'mock_sample',
    publicationStatus: 'sample_published',
    modules: [
      {
        id: 'py-mod-1',
        orderIndex: 1,
        title: 'Foundations, Variables & Core Types',
        description:
          'Understand how Python executes code, configure your environment cleanly, and work with core scalar types.',
        estimatedHours: 4,
        topics: [
          {
            id: 'py-top-1',
            title: 'Python Setup & First Script',
            summary: 'Why Python leads AI & automation engineering, plus running your first clean script.',
            lessons: [
              {
                id: 'py-les-1',
                topicId: 'py-top-1',
                orderIndex: 1,
                title: 'How Python Works & Running Your First Program',
                estimatedMinutes: 25,
                prerequisites: ['None — beginner entry point'],
                learningObjectives: [
                  'Explain why Python is suited for AI engineering and backend automation.',
                  'Write and run a Python script using clear output formatting.',
                  'Interpret basic Python syntax errors cleanly.',
                ],
                explanationParagraphs: [
                  'Python is an interpreted, high-level programming language designed for readability. Instead of wrestling with manual memory pointers before solving a problem, Python lets you express business logic and data pipelines in clean statements.',
                  'In AI Engineering and automation workflows, Python acts as the orchestration glue: connecting data loaders, REST APIs, model SDKs, test runners, and evaluation harnesses.',
                ],
                stepByStepPoints: [
                  'Verify Python 3.12 is active inside a project virtual environment.',
                  'Create a dedicated source file (for example, hello_learnmate.py) instead of running unrepeatable shell snippets.',
                  'Use f-strings for readable structured terminal output.',
                ],
                realWorldExample:
                  'Before calling an LLM API or loading a dataset, production CLI scripts print a startup diagnostic banner confirming the active environment and configuration.',
                codeExample: {
                  title: 'Startup Diagnostic Banner with f-strings',
                  language: 'python',
                  code: `course_name = "Python for AI Engineering"\nmodule_number = 1\nis_ready = True\n\nprint(f"Course: {course_name}")\nprint(f"Module {module_number} status -> Ready: {is_ready}")`,
                  expectedOutput:
                    'Course: Python for AI Engineering\nModule 1 status -> Ready: True',
                  lineNotes: [
                    'Line 1: Binds a string literal to `course_name` using snake_case naming.',
                    'Line 2: Stores an integer (`int`) representing the starting module.',
                    'Line 3: Stores a Boolean flag (`True`/`False` must be capitalized in Python).',
                    'Lines 5–6: f-strings (`f"..."`) evaluate variables inside `{}` directly at runtime.',
                  ],
                },
                practiceActivity: {
                  title: 'Create Your Study Profile Output',
                  instructions:
                    'Define variables for your target role (`role`), weekly study hours (`hours_per_week`), and print a concise summary line using an f-string.',
                  starterCode: `role = "AI Engineer"\nhours_per_week = 10\n\n# Print: Target: AI Engineer | Study budget: 10 hrs/week\n`,
                  hint: 'Use `print(f"Target: {role} | Study budget: {hours_per_week} hrs/week")` cleanly on line 4.',
                  expectedOutcome:
                    'Target: AI Engineer | Study budget: 10 hrs/week',
                },
                commonMistakes: [
                  'Writing `true` in lowercase instead of `True` raises `NameError`.',
                  'Forgetting the leading `f` before quotes prints `{role}` literally instead of its value.',
                ],
                takeaways: [
                  'Prefer `snake_case` names for variables and `.py` filenames.',
                  'Use f-strings (`f"..."`) as your default formatting style.',
                ],
                videoResource: {
                  id: 'vid-py-1',
                  title: 'Python Environment Setup & Clean First Program (Placeholder)',
                  channelName: 'Sample Reference Channel',
                  youtubeUrl: 'https://www.youtube.com/watch?v=rfscVS0vtbw',
                  durationText: '14:20',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Phase 8 will replace this placeholder with verified YouTube IFrame playback.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
              {
                id: 'py-les-2',
                topicId: 'py-top-1',
                orderIndex: 2,
                title: 'Variables, Strings, Numbers & Safe Type Conversion',
                estimatedMinutes: 30,
                prerequisites: ['How Python Works & Running Your First Program'],
                learningObjectives: [
                  'Distinguish `str`, `int`, `float`, and `bool` types.',
                  'Convert user or JSON string inputs safely before performing arithmetic.',
                ],
                explanationParagraphs: [
                  'Every input coming from a terminal prompt, CSV cell, or web form starts as text (`str`). Trying to add `"2"` + `3` fails in Python with a `TypeError` because Python refuses to guess whether you meant string concatenation or math.',
                  'Explicit conversion functions such as `int()`, `float()`, and `str()` turn ambiguous text into predictable values early at the system boundary.',
                ],
                stepByStepPoints: [
                  'Inspect variable types with `type(value)` when debugging unfamiliar payloads.',
                  'Normalize whitespace on text inputs using `.strip()` before converting.',
                  'Use descriptive variable names (`latency_ms`, `retry_count`) rather than single letters.',
                ],
                realWorldExample:
                  'An API response returns `"temperature": "0.3"` as a string; converting it once with `float(raw_temp)` protects downstream calculations.',
                codeExample: {
                  title: 'Safe Numeric Conversion for Study Tracking',
                  language: 'python',
                  code: `raw_minutes = " 45 "\nminutes = int(raw_minutes.strip())\nhours = minutes / 60\n\nprint(f"{minutes} minutes = {hours:.2f} hours")`,
                  expectedOutput: '45 minutes = 0.75 hours',
                  lineNotes: [
                    'Line 1: Simulates raw text input with leading/trailing spaces.',
                    'Line 2: `.strip()` removes outer spaces before `int()` parses `45`.',
                    'Line 3: Division `/` always produces a `float` (`0.75`).',
                    'Line 5: `:.2f` formats the float to 2 decimal places.',
                  ],
                },
                practiceActivity: {
                  title: 'Compute Daily Completion Ratio',
                  instructions:
                    'Convert `completed_raw = "3"` and `total_raw = "5"` to integers and print `"Progress: 60%"`.',
                  starterCode: `completed_raw = "3"\ntotal_raw = "5"\n\n# Convert and compute integer percentage\n`,
                  hint: 'Compute `percent = int(int(completed_raw) / int(total_raw) * 100)`.',
                  expectedOutcome: 'Progress: 60%',
                },
                commonMistakes: [
                  'Passing `"3.5"` directly into `int()` raises `ValueError`; convert with `float()` first if decimals are possible.',
                ],
                takeaways: [
                  'Convert untrusted string inputs once at entry boundaries.',
                  'Never rely on implicit string-number coercion.',
                ],
                videoResource: {
                  id: 'vid-py-2',
                  title: 'Python Types & Conversions Walkthrough (Placeholder)',
                  channelName: 'Sample Reference Channel',
                  youtubeUrl: 'https://www.youtube.com/watch?v=kqtD5dpn9C8',
                  durationText: '11:45',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Frontend placeholder — live embedding arrives in Phase 8.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
            ],
          },
        ],
      },
      {
        id: 'py-mod-2',
        orderIndex: 2,
        title: 'Control Flow & Core Data Structures',
        description:
          'Write readable conditional branches, loops, lists, dictionaries, and comprehensions for real workflows.',
        estimatedHours: 6,
        topics: [
          {
            id: 'py-top-2',
            title: 'Conditions, Loops & Lists',
            summary: 'Control execution paths cleanly and iterate over collections without off-by-one bugs.',
            lessons: [
              {
                id: 'py-les-3',
                topicId: 'py-top-2',
                orderIndex: 1,
                title: 'Conditional Guard Clauses & Readable Loops',
                estimatedMinutes: 35,
                prerequisites: ['Variables, Strings, Numbers & Safe Type Conversion'],
                learningObjectives: [
                  'Replace deeply nested `if` blocks with flat guard conditions.',
                  'Iterate cleanly with `for` loops and list comprehensions.',
                ],
                explanationParagraphs: [
                  'Conditional logic governs validation, retries, and workflow routing. Deeply nested `if/else` trees are hard to trace; returning early for invalid states keeps business logic flat and scannable.',
                  'Python `for` loops iterate directly over collection elements rather than manual index counters.',
                ],
                stepByStepPoints: [
                  'Handle missing or empty inputs first using early returns or `continue`.',
                  'Use `enumerate(items, start=1)` when you need both item number and value.',
                  'Reserve list comprehensions for clear single-purpose filtering/mapping.',
                ],
                realWorldExample:
                  'Filtering out empty or skipped quiz answers before calculating a learner score.',
                codeExample: {
                  title: 'Filtering High-Priority Study Tasks',
                  language: 'python',
                  code: `tasks = ["setup venv", "", "practice loops", "review notes"]\nclean_tasks = [t.strip().title() for t in tasks if t.strip()]\n\nfor idx, task in enumerate(clean_tasks, start=1):\n    print(f"{idx}. {task}")`,
                  expectedOutput: '1. Setup Venv\n2. Practice Loops\n3. Review Notes',
                  lineNotes: [
                    'Line 2: Skips empty strings with `if t.strip()` and normalizes casing cleanly.',
                    'Line 4: `enumerate(..., start=1)` avoids manual `i += 1` bookkeeping.',
                  ],
                },
                practiceActivity: {
                  title: 'Filter Passing Scores',
                  instructions:
                    'Given `scores = [45, 78, 92, 55, 84]`, build a list `passing` containing values >= 70 and print its count.',
                  starterCode: `scores = [45, 78, 92, 55, 84]\n# Build passing list and print count\n`,
                  hint: 'Use `passing = [s for s in scores if s >= 70]`.',
                  expectedOutcome: '3 passing scores: [78, 92, 84]',
                },
                commonMistakes: [
                  'Mutating a list while iterating directly over it skips elements silently.',
                ],
                takeaways: [
                  'Prefer flat conditions and direct iteration over manual index loops.',
                ],
                videoResource: {
                  id: 'vid-py-3',
                  title: 'Loops & Comprehensions in Practice (Placeholder)',
                  channelName: 'Sample Reference Channel',
                  youtubeUrl: 'https://www.youtube.com/watch?v=6iF8Xb7Z3wQ',
                  durationText: '16:10',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Demo preview card — verified YouTube Data API / IFrame integration planned for Phase 8.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
            ],
          },
          {
            id: 'py-top-3',
            title: 'Dictionaries, Sets & Structured Payloads',
            summary: 'Model JSON payloads cleanly using dictionaries and safe `.get()` lookups.',
            lessons: [
              {
                id: 'py-les-4',
                topicId: 'py-top-3',
                orderIndex: 1,
                title: 'Dictionaries & Safe Nested Payload Lookups',
                estimatedMinutes: 30,
                prerequisites: ['Conditional Guard Clauses & Readable Loops'],
                learningObjectives: [
                  'Look up optional dictionary fields without raising `KeyError`.',
                  'Use sets to eliminate duplicate tags or topic keys cleanly.',
                ],
                explanationParagraphs: [
                  'Nearly every REST API, configuration payload, and LLM JSON response maps directly to Python dictionaries (`dict[str, Any]`).',
                  'Using `payload.get("field", default)` prevents brittle crashes when optional keys are absent.',
                ],
                stepByStepPoints: [
                  'Access optional fields with `.get(key, default)`.',
                  'Use `dict.items()` to iterate over keys and values together.',
                ],
                realWorldExample:
                  'Parsing course progress summaries returned by a FastAPI JSON endpoint.',
                codeExample: {
                  title: 'Summarizing Module Progress Safely',
                  language: 'python',
                  code: `module = {"title": "Python Core", "completed": 3, "total": 4}\npercent = round(module.get("completed", 0) / module.get("total", 1) * 100)\nprint(f"{module['title']}: {percent}%")`,
                  expectedOutput: 'Python Core: 75%',
                  lineNotes: [
                    'Line 2: Uses safe `.get()` fallbacks to prevent missing-key or zero-division errors.',
                  ],
                },
                practiceActivity: {
                  title: 'Deduplicate Course Tags',
                  instructions:
                    'Normalize `raw_tags = ["python", "AI", "python", "testing"]` into lowercase unique sorted tags.',
                  starterCode: `raw_tags = ["python", "AI", "python", "testing"]\n# Normalize to sorted unique lowercase tags\n`,
                  hint: 'Combine `{t.lower() for t in raw_tags}` with `sorted(...)`.',
                  expectedOutcome: "['ai', 'python', 'testing']",
                },
                commonMistakes: [
                  'Using `{}` expecting an empty `set` creates an empty `dict`; always write `set()`.',
                ],
                takeaways: [
                  'Dictionaries model structured records; sets enforce uniqueness cleanly.',
                ],
                videoResource: {
                  id: 'vid-py-4',
                  title: 'Python Dictionaries for API Data (Placeholder)',
                  channelName: 'Sample Reference Channel',
                  youtubeUrl: 'https://www.youtube.com/watch?v=daefaLgNkw0',
                  durationText: '13:50',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Placeholder lesson video entry.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
            ],
          },
        ],
      },
    ],
  },
  {
    id: 'course-flm-ai',
    slug: 'flm-ai-mastery-reference',
    version: '1.0.0-flm-ref',
    title: "FLM's AI Mastery (Python to Agentic AI)",
    category: 'AI Engineering',
    description:
      'Reference course built from the official FLM 16-module syllabus covering Python, Git workflows, Prompt/Context Engineering, FastAPI, RAG, LangGraph, MCP/A2A, and LLMOps.',
    difficulty: 'intermediate',
    estimatedHours: 64,
    learningOutcomes: [
      'Master Python foundations, Git workflows, SQL, REST APIs, and FastAPI services.',
      'Design production RAG assistants with LangChain and stateful multi-step agents with LangGraph.',
      'Evaluate, secure, observe, and deploy AI-assisted applications cleanly.',
    ],
    prerequisites: ['Basic problem-solving mindset', 'Access to Python 3.12+ environment'],
    sourceAttribution: 'Official FLM AI Mastery Syllabus (Imported Reference Sample)',
    provenance: 'flm_reference',
    publicationStatus: 'sample_published',
    modules: [
      {
        id: 'flm-mod-1',
        orderIndex: 1,
        title: 'Python for AI Development',
        description:
          'Syllabus focus: Introduction, Fundamentals, Functions and code, Data handling, Reliability, and OOP essentials for AI development.',
        estimatedHours: 8,
        topics: [
          {
            id: 'flm-top-1',
            title: 'Introduction, Setup & Python Fundamentals',
            summary: 'Core programming logic, Python setup, variables, types, operators, and control flow.',
            lessons: [
              {
                id: 'flm-les-1',
                topicId: 'flm-top-1',
                orderIndex: 1,
                title: 'FLM Module 1.1 — Python Setup & Fundamentals',
                estimatedMinutes: 45,
                prerequisites: ['None — FLM Module 1 entry'],
                learningObjectives: [
                  'Set up Python, VS Code, and a structured project folder cleanly.',
                  'Write conditional logic and loops using variables and explicit type conversions.',
                ],
                explanationParagraphs: [
                  'This sample classroom lesson combines the official FLM Module 1 syllabus concepts with HK LearnMate structured teaching examples.',
                  'Every FLM syllabus concept is tracked alongside clear examples and hands-on practice rather than remaining a bare topic bullet.',
                ],
                stepByStepPoints: [
                  'Inspect official FLM concepts: Programming logic, Variables, Types, Operators, Conditionals, Loops.',
                  'Practise writing structured scripts before moving to collections and APIs.',
                ],
                realWorldExample:
                  'Reading raw environment settings and validating model configuration values at application startup.',
                codeExample: {
                  title: 'Typed Configuration Validation Snippet',
                  language: 'python',
                  code: `model_name: str = "qwen2.5:1.5b"\nmax_tokens: int = 512\nprint(f"Configured {model_name} with budget={max_tokens}")`,
                  expectedOutput: 'Configured qwen2.5:1.5b with budget=512',
                  lineNotes: ['Uses explicit PEP 484 type hints aligned with Module 1 syllabus.'],
                },
                practiceActivity: {
                  title: 'CSV/JSON Business Data Readiness Check',
                  instructions:
                    'Write a snippet verifying a JSON record has both `customer` and `amount` keys.',
                  starterCode: `record = {"customer": "Acme", "amount": 250}\n# Validate required keys\n`,
                  hint: 'Use `all(k in record for k in ("customer", "amount"))`.',
                  expectedOutcome: 'Valid business record',
                },
                commonMistakes: ['Ignoring type mismatches when reading external JSON payloads.'],
                takeaways: ['FLM syllabus items stay preserved verbatim and separated from teaching commentary.'],
                videoResource: {
                  id: 'vid-flm-1',
                  title: 'Python for AI Foundations (Sample Placeholder)',
                  channelName: 'Sample FLM Companion',
                  youtubeUrl: 'https://www.youtube.com/watch?v=_uQrJ0TkZlc',
                  durationText: '18:00',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Sample reference resource — verification happens in Phase 8.',
                  isWatched: false,
                },
                provenance: 'flm_reference',
              },
            ],
          },
        ],
      },
      {
        id: 'flm-mod-11',
        orderIndex: 11,
        title: 'RAG & Knowledge Assistants with LangChain',
        description:
          'Syllabus focus: Embeddings, chunking, vector retrieval, grounded generation, and citation checks.',
        estimatedHours: 8,
        topics: [
          {
            id: 'flm-top-11',
            title: 'Document Chunking & Grounded Retrieval',
            summary: 'Split source files cleanly and ground LLM answers on verified context.',
            lessons: [
              {
                id: 'flm-les-11',
                topicId: 'flm-top-11',
                orderIndex: 1,
                title: 'FLM Module 11.1 — Chunking & Grounded Context',
                estimatedMinutes: 40,
                prerequisites: ['Module 9 LLM APIs & SDKs'],
                learningObjectives: [
                  'Choose overlap sizes and metadata tags for reliable document retrieval.',
                ],
                explanationParagraphs: [
                  'Retrieval-Augmented Generation succeeds or fails on chunk quality and metadata filtering before generation even starts.',
                ],
                stepByStepPoints: [
                  'Preserve source filename and section headers in chunk metadata.',
                  'Include overlap tokens so boundary definitions are never split in half.',
                ],
                realWorldExample:
                  'Answering learner questions directly from course manuals with explicit source tags.',
                practiceActivity: {
                  title: 'Design Chunk Metadata Schema',
                  instructions: 'Sketch keys needed on each stored chunk for provenance checks.',
                  starterCode: `chunk_meta = {"source": "", "section": "", "chunk_index": 0}`,
                  hint: 'Always keep `source_id`, `version`, and `section_heading`.',
                  expectedOutcome: 'Traceable chunk metadata payload',
                },
                commonMistakes: ['Indexing raw text without preserving source attribution or course version.'],
                takeaways: ['Traceable metadata prevents hallucinated citations.'],
                videoResource: {
                  id: 'vid-flm-11',
                  title: 'RAG Architecture Explained (Sample Placeholder)',
                  channelName: 'Sample AI Engineering',
                  youtubeUrl: 'https://www.youtube.com/watch?v=T-D1OfcDW1M',
                  durationText: '15:30',
                  embeddingStatus: 'open_external_required',
                  relevanceNote: 'Demonstrates external-link fallback UI state when embedding is disabled.',
                  isWatched: false,
                },
                provenance: 'flm_reference',
              },
            ],
          },
        ],
      },
    ],
  },
  {
    id: 'course-devops',
    slug: 'devops-engineering-foundations',
    version: '1.0.0-sample',
    title: 'DevOps Engineering & Cloud Delivery',
    category: 'Cloud & DevOps',
    description:
      'Practical progression across Linux essentials, Git, Docker containers, CI/CD pipelines, Kubernetes orchestration, and observability.',
    difficulty: 'intermediate',
    estimatedHours: 42,
    learningOutcomes: [
      'Containerize web backends reliably using multi-stage Docker builds.',
      'Automate lint, test, and build pipelines cleanly with CI/CD workflows.',
    ],
    prerequisites: ['Comfort with terminal commands and basic scripting'],
    sourceAttribution: 'HK LearnMate Sample Catalogue (Frontend Preview)',
    provenance: 'mock_sample',
    publicationStatus: 'sample_published',
    modules: [
      {
        id: 'dev-mod-1',
        orderIndex: 1,
        title: 'Linux Shell, Processes & Git Workflows',
        description: 'Essential command-line fluency and branching workflows for CI/CD teams.',
        estimatedHours: 6,
        topics: [
          {
            id: 'dev-top-1',
            title: 'Permissions, Logs & Branch Hygiene',
            summary: 'Diagnose service issues via exit codes and structured logs.',
            lessons: [
              {
                id: 'dev-les-1',
                topicId: 'dev-top-1',
                orderIndex: 1,
                title: 'Inspecting Service Logs & Exit Codes Safely',
                estimatedMinutes: 30,
                prerequisites: ['Basic terminal usage'],
                learningObjectives: ['Verify service health via exit codes and log filters.'],
                explanationParagraphs: [
                  'Reliable automation starts with predictable non-zero exit codes whenever configuration or health checks fail.',
                ],
                stepByStepPoints: ['Check `systemctl` / process status and non-zero exit signals.'],
                realWorldExample: 'Failing a CI build immediately when database migrations raise an error.',
                practiceActivity: {
                  title: 'Inspect Health Endpoint',
                  instructions: 'Verify how a readiness probe reports DB connectivity.',
                  starterCode: `# Expected GET /api/v1/health -> {"status": "ok"}`,
                  hint: 'Always separate liveness from DB readiness.',
                  expectedOutcome: 'JSON status ok',
                },
                commonMistakes: ['Swallowing errors with `|| true` inside deployment scripts.'],
                takeaways: ['Fail loudly on misconfiguration before traffic reaches a service.'],
                videoResource: {
                  id: 'vid-dev-1',
                  title: 'DevOps Linux & Git Essentials (Sample Placeholder)',
                  channelName: 'Sample DevOps Lab',
                  youtubeUrl: 'https://www.youtube.com/watch?v=9pZ2xmsSDdo',
                  durationText: '19:40',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Frontend sample placeholder.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
            ],
          },
        ],
      },
    ],
  },
  {
    id: 'course-playwright',
    slug: 'playwright-automation-testing',
    version: '1.0.0-sample',
    title: 'Playwright Automation Testing',
    category: 'QA Automation',
    description:
      'Design resilient browser end-to-end suites with locators, auto-waiting assertions, Page Object patterns, and CI reporting.',
    difficulty: 'advanced',
    estimatedHours: 24,
    learningOutcomes: [
      'Eliminate flaky `sleep()` calls with web-first assertions.',
      'Structure scalable Page Object fixtures integrated into CI pipelines.',
    ],
    prerequisites: ['Basic TypeScript or Python programming'],
    sourceAttribution: 'HK LearnMate Sample Catalogue (Frontend Preview)',
    provenance: 'mock_sample',
    publicationStatus: 'sample_published',
    modules: [
      {
        id: 'pw-mod-1',
        orderIndex: 1,
        title: 'Resilient Locators & Web-First Assertions',
        description: 'Build deterministic E2E specs resilient to layout shifts.',
        estimatedHours: 5,
        topics: [
          {
            id: 'pw-top-1',
            title: 'Role-Based Locators & Isolation',
            summary: 'Target accessible UI roles (`getByRole`) instead of brittle CSS paths.',
            lessons: [
              {
                id: 'pw-les-1',
                topicId: 'pw-top-1',
                orderIndex: 1,
                title: 'Accessible Locators & Deterministic Waiting',
                estimatedMinutes: 35,
                prerequisites: ['Basic HTML DOM understanding'],
                learningObjectives: ['Write self-healing tests anchored on ARIA roles and labels.'],
                explanationParagraphs: [
                  'Role-based locators validate both functional workflow and accessibility semantics simultaneously.',
                ],
                stepByStepPoints: [
                  'Prefer `getByRole("button", { name: "..." })` over brittle class selectors.',
                ],
                realWorldExample: 'Testing multi-user isolation without relying on fixed 2-second sleeps.',
                practiceActivity: {
                  title: 'Refactor Fragile CSS Selector',
                  instructions: 'Convert `.btn-primary:nth-child(2)` into an accessible role assertion.',
                  starterCode: `// await page.click('.btn-primary:nth-child(2)')`,
                  hint: 'Use `getByRole("button", { name: "Approve Plan" })`.',
                  expectedOutcome: 'Accessible role locator',
                },
                commonMistakes: ['Chaining brittle `div > div > span` DOM selectors.'],
                takeaways: ['Accessible HTML produces naturally testable UI flows.'],
                videoResource: {
                  id: 'vid-pw-1',
                  title: 'Playwright Best Practices (Sample Placeholder)',
                  channelName: 'Sample QA Guild',
                  youtubeUrl: 'https://www.youtube.com/watch?v=wawbt1cATRQ',
                  durationText: '12:15',
                  embeddingStatus: 'placeholder_preview',
                  relevanceNote: 'Frontend sample placeholder.',
                  isWatched: false,
                },
                provenance: 'mock_sample',
              },
            ],
          },
        ],
      },
    ],
  },
];

export const INITIAL_ENROLMENTS: CourseEnrolment[] = [
  {
    id: 'enr-1',
    courseId: 'course-python-dev',
    enrolledAt: '2026-12-08',
    lastAccessedAt: '2 hours ago',
    lastLessonId: 'py-les-2',
    completedLessonIds: ['py-les-1'],
    inProgressLessonIds: ['py-les-2'],
    watchedVideoIds: ['vid-py-1'],
    completedPracticeIds: ['py-les-1'],
  },
  {
    id: 'enr-2',
    courseId: 'course-flm-ai',
    enrolledAt: '2026-12-10',
    lastAccessedAt: 'Yesterday',
    lastLessonId: 'flm-les-1',
    completedLessonIds: [],
    inProgressLessonIds: ['flm-les-1'],
    watchedVideoIds: [],
    completedPracticeIds: [],
  },
];

export const INITIAL_PLAN_DRAFT: LearningPlanDraft = {
  id: 'plan-draft-01',
  goalStatement:
    'I want to learn Python from beginner to advanced and become capable of building real-world AI backends.',
  currentLevel: 'beginner',
  targetOutcome: 'Job-ready Python + FastAPI + AI integration engineer',
  dailyStudyHours: 2,
  estimatedTotalWeeks: 8,
  title: 'Personalised Python & AI Backend Mastery Plan',
  summary:
    'Generated sample plan pacing 2 hours/day across 8 weeks: Python syntax, data structures, testing, FastAPI backends, and a capstone API service.',
  prerequisitesIdentified: [
    'Basic terminal navigation & file directory organization',
    'Understanding variables, loops, and JSON data formats',
  ],
  status: 'draft_preview',
  provenance: 'ai_preview',
  updatedAt: 'Preview Draft (Unsaved Frontend State)',
  modules: [
    {
      id: 'pm-1',
      orderIndex: 1,
      title: 'Python Foundations & Clean Tooling',
      description: 'Install Python 3.12, master virtual environments, scalar types, and control flow.',
      durationHours: 10,
      topics: [
        {
          id: 'pt-1',
          title: 'Environment Setup, Types & f-strings',
          estimatedMinutes: 60,
          objectives: ['Configure venv and run modular scripts reliably'],
        },
        {
          id: 'pt-2',
          title: 'Conditionals, Loops & List Comprehensions',
          estimatedMinutes: 75,
          objectives: ['Write flat guard clauses and readable iterations'],
        },
      ],
    },
    {
      id: 'pm-2',
      orderIndex: 2,
      title: 'Data Structures, Files & Error Handling',
      description: 'Manipulate dicts, CSV/JSON files, and defensive try/except blocks.',
      durationHours: 12,
      topics: [
        {
          id: 'pt-3',
          title: 'Dictionaries, Sets & JSON Schemas',
          estimatedMinutes: 60,
          objectives: ['Handle nested API payloads safely'],
        },
      ],
    },
    {
      id: 'pm-3',
      orderIndex: 3,
      title: 'Pytest, FastAPI & Production Capstone',
      description: 'Build typed REST endpoints backed by SQL and automated pytest verification.',
      durationHours: 18,
      topics: [
        {
          id: 'pt-4',
          title: 'FastAPI Routing & Pydantic Validation',
          estimatedMinutes: 90,
          objectives: ['Expose validated REST endpoints with clear error codes'],
        },
      ],
    },
  ],
};

export const INITIAL_ADVISOR_HISTORY: AdvisorTurn[] = [
  {
    id: 'adv-1',
    role: 'advisor',
    content:
      'Welcome to the AI Learning Advisor (Frontend Preview). Describe your target skill or role, what you already know, and how many hours per day you can study. I will outline prerequisites and build an editable curriculum plan for your review.',
    createdAt: 'Now',
    isMockPreview: true,
  },
];

export const INITIAL_NOTES: LearnerNote[] = [
  {
    id: 'note-1',
    courseId: 'course-python-dev',
    lessonId: 'py-les-1',
    title: 'f-strings & Type Conversion Rules',
    content:
      'Always `.strip()` user or CSV strings before calling `int()` or `float()`. Validate external inputs once at module boundaries.',
    tags: ['python', 'foundations'],
    isBookmarked: true,
    updatedAt: 'Today',
  },
  {
    id: 'note-2',
    courseId: 'course-flm-ai',
    lessonId: 'flm-les-11',
    title: 'RAG Provenance Checklist',
    content:
      'Store `source_id`, `course_version`, and heading context on every indexed document chunk so answers stay traceable.',
    tags: ['rag', 'flm-reference'],
    isBookmarked: false,
    updatedAt: 'Yesterday',
  },
];

export const INITIAL_ACTIVITY: ActivityEvent[] = [
  {
    id: 'act-1',
    label: 'Completed lesson: How Python Works & Running Your First Program',
    courseTitle: 'Complete Python Development',
    category: 'lesson',
    timestampLabel: '2 hours ago',
  },
  {
    id: 'act-2',
    label: 'Saved personal note: f-strings & Type Conversion Rules',
    courseTitle: 'Complete Python Development',
    category: 'note',
    timestampLabel: '2 hours ago',
  },
  {
    id: 'act-3',
    label: 'Started reference course: FLM Module 1.1',
    courseTitle: "FLM's AI Mastery (Python to Agentic AI)",
    category: 'lesson',
    timestampLabel: 'Yesterday',
  },
];
