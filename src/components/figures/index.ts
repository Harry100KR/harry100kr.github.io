import GateBars from "./GateBars.astro";
import LimitBars from "./LimitBars.astro";
import ScheduleDelay from "./ScheduleDelay.astro";
import TriageBars from "./TriageBars.astro";

/** Figures a post can name in its front matter to lead with on the home page. */
export const figures: Record<
  string,
  typeof GateBars | typeof LimitBars | typeof ScheduleDelay | typeof TriageBars
> = {
  "gate-bars": GateBars,
  "limit-bars": LimitBars,
  "schedule-delay": ScheduleDelay,
  "triage-bars": TriageBars,
};
