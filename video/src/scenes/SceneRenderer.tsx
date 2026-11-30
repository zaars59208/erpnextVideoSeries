import type { Visual } from "../lesson/types";
import { BulletListScene } from "./BulletListScene";
import { BusinessExampleScene } from "./BusinessExampleScene";
import { ChapterScene } from "./ChapterScene";
import { CodeScene } from "./CodeScene";
import { ComparisonScene } from "./ComparisonScene";
import { DashboardScene } from "./DashboardScene";
import { DiagramScene } from "./DiagramScene";
import { IntroScene } from "./IntroScene";
import { OutroScene } from "./OutroScene";
import { QuizScene } from "./QuizScene";
import { ScreenRecordingScene } from "./ScreenRecordingScene";
import { SummaryScene } from "./SummaryScene";
import { TitleScene } from "./TitleScene";
import { WorkflowScene } from "./WorkflowScene";

/**
 * One component per schema template. The `never` check makes TypeScript fail
 * the build if a template is added to the schema without a component.
 */
export const SceneRenderer: React.FC<{ visual: Visual }> = ({ visual }) => {
  switch (visual.template) {
    case "intro":
      return <IntroScene visual={visual} />;
    case "chapter":
      return <ChapterScene visual={visual} />;
    case "title":
      return <TitleScene visual={visual} />;
    case "bullet_list":
      return <BulletListScene visual={visual} />;
    case "comparison":
      return <ComparisonScene visual={visual} />;
    case "workflow":
      return <WorkflowScene visual={visual} />;
    case "diagram":
      return <DiagramScene visual={visual} />;
    case "business_example":
      return <BusinessExampleScene visual={visual} />;
    case "dashboard":
      return <DashboardScene visual={visual} />;
    case "screen_recording":
      return <ScreenRecordingScene visual={visual} />;
    case "code_explanation":
      return <CodeScene visual={visual} />;
    case "quiz":
      return <QuizScene visual={visual} />;
    case "summary":
      return <SummaryScene visual={visual} />;
    case "outro":
      return <OutroScene visual={visual} />;
    default: {
      const unreachable: never = visual;
      throw new Error(`Unknown scene template: ${JSON.stringify(unreachable)}`);
    }
  }
};
