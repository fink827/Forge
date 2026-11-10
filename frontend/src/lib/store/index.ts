"use client";
// The one app store, assembled from per-area slices so two people rarely edit the same file
// (docs/TEAM.md). Components keep importing `useForge` and the helpers from "@/lib/store".
import { create } from "zustand";
import { createAgentSlice, type AgentSlice } from "./agent";
import { createCoreSlice, type CoreSlice } from "./core";
import { createGenSlice, type GenSlice } from "./generative";
import { createPartsSlice, type PartsSlice } from "./parts";
import { createSimSlice, type SimSlice } from "./sim";

export type ForgeState = CoreSlice & SimSlice & AgentSlice & PartsSlice & GenSlice;

export const useForge = create<ForgeState>()((...a) => ({
  ...createCoreSlice(...a),
  ...createSimSlice(...a),
  ...createAgentSlice(...a),
  ...createPartsSlice(...a),
  ...createGenSlice(...a),
}));

export { fmtArea, fmtLen, fmtVol } from "./core";
export type { CameraPreset, MeasurePoint, RightTab, Selection, SidebarSection, Tool, ViewSettings } from "./core";
export { caseName, feaView, simCases } from "./sim";
export type { FeaView, SimState } from "./sim";
export { genActive, genKey } from "./generative";
export type { GenState } from "./generative";
export type { ImportState } from "./parts";
