// Design-agent, vision and design-review state and actions.
import type { StateCreator } from "zustand";
import { api } from "../api";
import type { FixOutcome } from "../types";
import type { ForgeState } from "./index";
import { errOf } from "./util";

export interface AgentSlice {
  /** the check being fixed ("*" = fix all), while the fix is rebuilt and re-checked */
  fixing: string | null;
  /** the last design-review run on this project: what was kept, what was not, before → after */
  lastFix: null | { projectId: string; head: string | null; outcome: FixOutcome; version: number | null; reply: string };
  /** Design review: fix one option of one check, or (no arguments) every warning that needs no
   *  decision. The server rebuilds the part and keeps a fix only if its check then passes. */
  fixChecks: (checkId?: string, option?: number, text?: string) => Promise<void>;
}

export const createAgentSlice: StateCreator<ForgeState, [], [], AgentSlice> = (set, get) => ({
  fixing: null,
  lastFix: null,
  fixChecks: async (checkId, option, text) => {
    const p = get().project;
    if (!p || get().busy || get().fixing) return;
    set({ fixing: checkId ?? "*", busy: { kind: "build", label: "Fixing, rebuilding and re-checking" }, error: null });
    try {
      // `expect`: the server applies the option only if it still reads as it was shown here
      const res = await api.fix(p.id, checkId ? { check_id: checkId, option: option ?? 0, expect: text } : {});
      set({ project: res.project, lastFix: { projectId: p.id, head: res.project.head_version_id, outcome: res.outcome, version: res.version?.number ?? null, reply: res.reply.content } });
      if (res.build) {
        set({ build: res.build, selection: null, measure: [], highlightParams: res.outcome.changes.map((c) => c.param) });
        setTimeout(() => get().setHighlight([]), 2600);
        await get().refreshLists();
      } else if (get().rightTab !== "assistant") {
        // nothing was kept: show why (the card's "Last fix" lists what was tried and what the rebuilt part measured)
        set({ rightTab: "analysis" });
      }
    } catch (e) {
      set({ error: errOf(e) });
    }
    set({ fixing: null, busy: null });
  },
});
