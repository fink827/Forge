// Design-agent, vision and design-review state and actions (stream A). Empty until the agent lands.
import type { StateCreator } from "zustand";
import type { ForgeState } from "./index";

// eslint-disable-next-line @typescript-eslint/no-empty-object-type
export interface AgentSlice {}

export const createAgentSlice: StateCreator<ForgeState, [], [], AgentSlice> = () => ({});
