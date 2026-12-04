/* AUTO-GENERATED from schemas/render-props.schema.json by 'npm run gen:types'. Do not edit. */

export type SchemaVersion = "1.0";
export type LessonId = string;
/**
 * Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. Official English ERPNext terms may stay in Latin script inside the Urdu sentence.
 */
export type Ur = string;
/**
 * The same text in English, keeping the official English term.
 */
export type En = string | null;
export type Language = "ur";
export type Difficulty = "beginner" | "intermediate" | "advanced";
export type DurationTargetS = number;
/**
 * Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. Official English ERPNext terms may stay in Latin script inside the Urdu sentence.
 */
export type Summary = string;
export type BusinessContext = string;
/**
 * @minItems 1
 * @maxItems 8
 */
export type LearningObjectives = [BilingualText, ...BilingualText[]];
export type Prerequisites = string[];
/**
 * @minItems 1
 */
export type Sources = [SourceReference, ...SourceReference[]];
export type Id = string;
export type Url = string;
export type Title = string;
export type RetrievedOn = string;
/**
 * The page's own 'updated' date, if given.
 */
export type Updated = string | null;
/**
 * Hash of the fetched page text.
 */
export type Sha256 = string | null;
export type Term = string;
/**
 * Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. Official English ERPNext terms may stay in Latin script inside the Urdu sentence.
 */
export type ExplanationUr = string;
export type Glossary = GlossaryTerm[];
/**
 * @minItems 3
 * @maxItems 80
 */
export type Scenes = [Scene, Scene, Scene, ...Scene[]];
export type SceneId = string;
/**
 * Spoken Urdu. Keep official English terms in Latin script.
 */
export type Text = string;
export type Term1 = string;
export type SayAs = string;
export type Pronunciations = Pronunciation[];
export type PauseAfterS = number;
export type Visual =
  | IntroVisual
  | ChapterVisual
  | TitleVisual
  | BulletListVisual
  | ComparisonVisual
  | WorkflowVisual
  | DiagramVisual
  | BusinessExampleVisual
  | DashboardVisual
  | ScreenRecordingVisual
  | CodeVisual
  | QuizVisual
  | SummaryVisual
  | OutroVisual;
export type Template = "intro";
export type Template1 = "chapter";
export type ChapterNumber = number;
export type Template2 = "title";
export type Template3 = "bullet_list";
/**
 * @minItems 1
 * @maxItems 6
 */
export type Bullets = [BulletItem, ...BulletItem[]];
/**
 * Icon vocabulary the video engine ships. Keep in sync with video/src/icons.
 */
export type IconName =
  | "item"
  | "stock"
  | "warehouse"
  | "customer"
  | "supplier"
  | "invoice"
  | "order"
  | "payment"
  | "accounting"
  | "report"
  | "chart"
  | "user"
  | "settings"
  | "automation"
  | "manufacturing"
  | "hr"
  | "check"
  | "warning"
  | "lightbulb"
  | "database"
  | "cloud"
  | "shop"
  | "truck";
export type Template4 = "comparison";
/**
 * @minItems 1
 * @maxItems 5
 */
export type Points = [BilingualText, ...BilingualText[]];
export type Tone = "negative" | "neutral" | "positive";
export type Template5 = "workflow";
/**
 * @minItems 2
 * @maxItems 8
 */
export type Steps = [WorkflowStep, WorkflowStep, ...WorkflowStep[]];
export type Id1 = string;
/**
 * Official ERPNext DocType name, e.g. 'Sales Order'.
 */
export type Doctype = string | null;
export type Template6 = "diagram";
export type Layout = "hub" | "hierarchy" | "grid";
/**
 * @minItems 2
 * @maxItems 10
 */
export type Nodes = [DiagramNode, DiagramNode, ...DiagramNode[]];
export type Id2 = string;
export type Source = string;
export type Target = string;
/**
 * @maxItems 20
 */
export type Edges = DiagramEdge[];
export type Template7 = "business_example";
export type Business = string;
/**
 * Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. Official English ERPNext terms may stay in Latin script inside the Urdu sentence.
 */
export type Scenario = string;
export type Value = string;
/**
 * @maxItems 6
 */
export type DataPoints = DataPoint[];
export type Template8 = "dashboard";
export type Value1 = number;
export type Prefix = string;
export type Suffix = string;
export type Decimals = number;
/**
 * @maxItems 4
 */
export type Metrics = Metric[];
export type Kind = "bar" | "line" | "donut";
/**
 * @minItems 2
 * @maxItems 12
 */
export type Points1 = [ChartSeriesPoint, ChartSeriesPoint, ...ChartSeriesPoint[]];
export type Label = string;
export type Value2 = number;
export type Template9 = "screen_recording";
/**
 * Demo script id under demos/ (Phase 8).
 */
export type RecordingId = string;
export type AtS = number;
export type DurationS = number;
export type X = number;
export type Y = number;
export type W = number;
export type H = number;
export type Zoom = number;
export type Highlights = Highlight[];
export type Template10 = "code_explanation";
export type Language1 = "python" | "javascript" | "json" | "bash" | "sql" | "jinja";
export type Code = string;
export type HighlightLines = number[];
export type Template11 = "quiz";
/**
 * Index into lesson.quiz
 */
export type QuestionIndex = number;
export type RevealAnswer = boolean;
export type Template12 = "summary";
/**
 * @minItems 1
 * @maxItems 6
 */
export type Points2 = [BilingualText, ...BilingualText[]];
export type Template13 = "outro";
export type NextLessonId = string | null;
export type Text1 = string;
export type ClaimKind = "documented" | "example" | "explanation";
export type SourceIds = string[];
/**
 * Short verbatim extracts from the cited source(s) that support a 'documented' claim. Checked word for word against the fetched official page.
 */
export type Quotes = string[];
export type Claims = Claim[];
export type MinDurationS = number;
export type Transition = "none" | "fade" | "slide_left" | "slide_up" | "scale" | "wipe";
/**
 * @minItems 2
 * @maxItems 4
 */
export type Options = [BilingualText, BilingualText, ...BilingualText[]];
export type CorrectIndex = number;
/**
 * Urdu, written in Urdu script (Arabic letters, like اردو), never English or Roman Urdu. Official English ERPNext terms may stay in Latin script inside the Urdu sentence.
 */
export type Explanation = string;
/**
 * @maxItems 10
 */
export type Quiz = QuizQuestion[];
export type Title1 = string;
export type Description = string;
export type Tags = string[];
export type CategoryId = string;
export type DefaultLanguage = string;
export type PrivacyStatus = "private" | "unlisted";
export type Fps = number;
export type Width = number;
export type Height = number;
export type TotalFrames = number;
/**
 * Series opener before the first scene.
 */
export type OpenerFrames = number;
export type SceneId1 = string;
export type StartFrame = number;
export type DurationFrames = number;
export type AudioFile = string | null;
/**
 * Speech starts at this offset in the scene.
 */
export type AudioStartFrame = number;
/**
 * Measured (audio) or estimated speech length.
 */
export type SpeechFrames = number;
export type TimingSource = string;
export type Scenes1 = TimelineScene[];
export type StartS = number;
export type Title2 = string;
export type Chapters = Chapter[];
export type StartFrame1 = number;
export type EndFrame = number;
export type Text2 = string;
export type Subtitles = SubtitleCue[];
export type BurnSubtitles = boolean;

/**
 * Exactly what the Remotion ``Lesson`` composition receives.
 */
export interface RenderProps {
  lesson: Lesson;
  timeline: Timeline;
  subtitles: Subtitles;
  burn_subtitles: BurnSubtitles;
  recordings: Recordings;
}
export interface Lesson {
  schema_version: SchemaVersion;
  lesson_id: LessonId;
  title: BilingualText;
  language: Language;
  difficulty: Difficulty;
  duration_target_s: DurationTargetS;
  summary: Summary;
  business_context: BusinessContext;
  learning_objectives: LearningObjectives;
  prerequisites: Prerequisites;
  sources: Sources;
  glossary: Glossary;
  scenes: Scenes;
  quiz: Quiz;
  youtube: YouTubeMetadata;
}
/**
 * On-screen text. ``ur`` is primary; ``en`` keeps the official English term.
 */
export interface BilingualText {
  ur: Ur;
  en: En;
}
export interface SourceReference {
  id: Id;
  url: Url;
  title: Title;
  retrieved_on: RetrievedOn;
  updated: Updated;
  sha256: Sha256;
}
export interface GlossaryTerm {
  term: Term;
  explanation_ur: ExplanationUr;
}
export interface Scene {
  scene_id: SceneId;
  /**
   * Set on the first scene of a YouTube chapter.
   */
  chapter_title: BilingualText | null;
  narration: Narration;
  visual: Visual;
  claims: Claims;
  min_duration_s: MinDurationS;
  transition_in: Transition;
}
export interface Narration {
  text: Text;
  pronunciations: Pronunciations;
  pause_after_s: PauseAfterS;
}
/**
 * How TTS should say an English term, e.g. 'ERPNext' -> 'E R P Next'.
 */
export interface Pronunciation {
  term: Term1;
  say_as: SayAs;
}
export interface IntroVisual {
  template: Template;
  headline: BilingualText;
  subheadline: BilingualText | null;
}
export interface ChapterVisual {
  template: Template1;
  chapter_number: ChapterNumber;
  title: BilingualText;
}
export interface TitleVisual {
  template: Template2;
  title: BilingualText;
  subtitle: BilingualText | null;
}
export interface BulletListVisual {
  template: Template3;
  heading: BilingualText;
  bullets: Bullets;
}
export interface BulletItem {
  text: BilingualText;
  icon: IconName | null;
}
export interface ComparisonVisual {
  template: Template4;
  heading: BilingualText;
  left: ComparisonColumn;
  right: ComparisonColumn;
}
export interface ComparisonColumn {
  title: BilingualText;
  points: Points;
  tone: Tone;
}
export interface WorkflowVisual {
  template: Template5;
  heading: BilingualText;
  steps: Steps;
}
export interface WorkflowStep {
  id: Id1;
  label: BilingualText;
  icon: IconName | null;
  doctype: Doctype;
}
export interface DiagramVisual {
  template: Template6;
  heading: BilingualText;
  layout: Layout;
  nodes: Nodes;
  edges: Edges;
}
export interface DiagramNode {
  id: Id2;
  label: BilingualText;
  icon: IconName | null;
}
export interface DiagramEdge {
  source: Source;
  target: Target;
  label: BilingualText | null;
}
export interface BusinessExampleVisual {
  template: Template7;
  heading: BilingualText;
  business: Business;
  scenario: Scenario;
  data_points: DataPoints;
}
export interface DataPoint {
  label: BilingualText;
  value: Value;
}
export interface DashboardVisual {
  template: Template8;
  heading: BilingualText;
  metrics: Metrics;
  chart: Chart | null;
}
export interface Metric {
  label: BilingualText;
  value: Value1;
  prefix: Prefix;
  suffix: Suffix;
  decimals: Decimals;
}
export interface Chart {
  kind: Kind;
  title: BilingualText | null;
  points: Points1;
}
export interface ChartSeriesPoint {
  label: Label;
  value: Value2;
}
export interface ScreenRecordingVisual {
  template: Template9;
  heading: BilingualText | null;
  recording_id: RecordingId;
  highlights: Highlights;
}
export interface Highlight {
  at_s: AtS;
  duration_s: DurationS;
  rect: NormalizedRect;
  label: BilingualText | null;
  zoom: Zoom;
}
/**
 * Rectangle in 0..1 coordinates of the recorded frame.
 */
export interface NormalizedRect {
  x: X;
  y: Y;
  w: W;
  h: H;
}
export interface CodeVisual {
  template: Template10;
  heading: BilingualText;
  language: Language1;
  code: Code;
  highlight_lines: HighlightLines;
}
export interface QuizVisual {
  template: Template11;
  question_index: QuestionIndex;
  reveal_answer: RevealAnswer;
}
export interface SummaryVisual {
  template: Template12;
  heading: BilingualText;
  points: Points2;
}
export interface OutroVisual {
  template: Template13;
  call_to_action: BilingualText;
  next_lesson_id: NextLessonId;
  next_lesson_title: BilingualText | null;
}
export interface Claim {
  text: Text1;
  kind: ClaimKind;
  source_ids: SourceIds;
  quotes: Quotes;
}
export interface QuizQuestion {
  question: BilingualText;
  options: Options;
  correct_index: CorrectIndex;
  explanation: Explanation;
}
export interface YouTubeMetadata {
  title: Title1;
  description: Description;
  tags: Tags;
  category_id: CategoryId;
  default_language: DefaultLanguage;
  privacy_status: PrivacyStatus;
}
export interface Timeline {
  fps: Fps;
  width: Width;
  height: Height;
  total_frames: TotalFrames;
  opener_frames: OpenerFrames;
  scenes: Scenes1;
  chapters: Chapters;
}
export interface TimelineScene {
  scene_id: SceneId1;
  start_frame: StartFrame;
  duration_frames: DurationFrames;
  audio_file: AudioFile;
  audio_start_frame: AudioStartFrame;
  speech_frames: SpeechFrames;
  timing_source: TimingSource;
}
export interface Chapter {
  start_s: StartS;
  title: Title2;
}
export interface SubtitleCue {
  start_frame: StartFrame1;
  end_frame: EndFrame;
  text: Text2;
}
/**
 * recording_id -> file under video/public/recordings/ (Phase 8).
 */
export interface Recordings {
  /**
   * This interface was referenced by `Recordings`'s JSON-Schema definition
   * via the `patternProperty` "^[a-z0-9][a-z0-9_\-]{0,63}$".
   */
  [k: string]: string;
}
