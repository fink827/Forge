// Finite-element analysis, convergence and sizing types (stream A).
import type { Spec } from "./common";

export type LoadDir = "normal" | [number, number, number];
export interface FeaLoad { faces: number[]; force_n: number; direction: LoadDir }
export interface FeaResult {
  component: string;
  material: { id: string; name: string; e_mpa: number; nu: number; strength_mpa: number; strength_kind: "yield" | "tensile" };
  mesh: { vertices: number; elements: number; dofs: number; element: string; size_mm: number };
  results: {
    volume_mm3: number; mass_g: number;
    max_von_mises_mpa: number; p99_von_mises_mpa: number; max_displacement_mm: number;
    safety_factor: number; safety_factor_p99: number; reaction_n: number[]; applied_n: number[];
    equilibrium_error: number; body_force_n?: number; gravity_g?: number;
  };
  surface: { positions: string; indices: string; von_mises: string; displacement: string; count: number };
  deform_scale: number;
  notes: string[];
  timing_ms: { mesh: number; solve: number; total: number };
}

export interface OptimizeEval { value: number; valid: boolean; sf?: number; mass_g?: number; max_disp_mm?: number; quality?: string; setup?: string; unit_hint?: string; phase?: "bracket" | "bisect" | "confirm"; ok?: boolean }
export interface ConvergenceRow { quality: "coarse" | "normal" | "fine"; elements: number; dofs: number; size_mm: number;
  p99_von_mises_mpa: number; max_von_mises_mpa: number; max_displacement_mm: number; safety_factor_p99: number; ms: number }
export interface ConvergenceResult { rows: ConvergenceRow[]; change_stress: number; change_disp: number; change_peak: number;
  verdict: "converged" | "nearly converged" | "not converged"; text: string }
export type ConvergenceEvent = ({ type: "row" } & ConvergenceRow) | { type: "result"; data: ConvergenceResult }
  | { type: "error"; message: string; errors: string[] };
export interface OptimizeStart { param: string; label: string; unit: string; from: number; target_sf: number; max_deflection_mm: number | null; load_n: number; min: number; max: number }
export type OptimizeEvent =
  | ({ type: "start" } & OptimizeStart)
  | ({ type: "eval" } & OptimizeEval)
  | { type: "result"; data: OptimizeResult }
  | { type: "error"; message: string; errors: string[] };
export interface OptimizeResult {
  param: string; label: string; unit: string; from: number; to: number; target_sf: number; load_n: number;
  final: OptimizeEval; start: OptimizeEval; mass_change_pct: number; evaluations: OptimizeEval[]; spec: Spec; setup: string;
  max_deflection_mm: number | null; size_mm: number;
}
