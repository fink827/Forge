// Part-library, manufacturing and assembly types. Add new types here, not in common.ts.
/** ISO 286 hole-basis fit: limits of hole and shaft and the clearance range (negative = interference). */
export interface FitLimits { code: string; lower_mm: number; upper_mm: number; min_mm: number; max_mm: number }
export interface FitResult {
  designation: string; code: string; size_mm: number; hole: FitLimits; shaft: FitLimits;
  min_clearance_mm: number; max_clearance_mm: number; kind: "clearance" | "transition" | "interference";
  use: string; printing_note: string;
}
