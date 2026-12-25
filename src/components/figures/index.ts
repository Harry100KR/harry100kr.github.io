import ScheduleDelay from "./ScheduleDelay.astro";
import TriageBars from "./TriageBars.astro";

/** Figures a post can name in its front matter to lead with on the home page. */
export const figures: Record<string, typeof ScheduleDelay | typeof TriageBars> =
  {
    "schedule-delay": ScheduleDelay,
    "triage-bars": TriageBars,
  };
