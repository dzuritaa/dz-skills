import { Composition } from "remotion";
import { H, PlanVideo, W, plan, totalFrames } from "./Plan";

export const RemotionRoot: React.FC = () => (
  <Composition id="Video" component={PlanVideo} durationInFrames={totalFrames()} fps={plan.fps ?? 30} width={W} height={H} />
);
