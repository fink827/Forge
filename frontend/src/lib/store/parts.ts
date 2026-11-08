// Part-library, manufacturing and assembly state and actions (stream B). Add yours here, not in core.ts.
import type { StateCreator } from "zustand";
import type { ForgeState } from "./index";

// eslint-disable-next-line @typescript-eslint/no-empty-object-type
export interface PartsSlice {}

export const createPartsSlice: StateCreator<ForgeState, [], [], PartsSlice> = () => ({});
