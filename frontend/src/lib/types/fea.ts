// Finite-element analysis, convergence and sizing types.
import type { Spec } from "./common";

export type LoadDir = "normal" | [number, number, number];
export interface FeaLoad { faces: number[]; force_n: number; direction: LoadDir }
export interface FeaNumbers {
  volume_mm3: number; mass_g: number;
  max_von_mises_mpa: number; p99_von_mises_mpa: number; max_displacement_mm: number;
  safety_factor: number; safety_factor_p99: number; reaction_n: number[]; applied_n: number[];
  equilibrium_error: number; body_force_n?: number; gravity_g?: number;
  /** with several load cases: the name of the governing one, whose numbers these are */
  case?: string;
}
/** One load case of a multi-case analysis: its own numbers and surface fields (same mesh). */
export interface FeaCaseResult { name: string; results: FeaNumbers; von_mises: string; displacement: string; deform_scale: number; notes: string[] }
/** The worst value of any load case at each point. */
export interface FeaEnvelope {
  von_mises: string; displacement_magnitude: string;
  max_von_mises_mpa: number; p99_von_mises_mpa: number; safety_factor: number; safety_factor_p99: number;
  max_displacement_mm: number; governing: string; governing_index: number;
  governing_displacement: string; governing_displacement_index: number;
}
export interface FeaResult {
  component: string;
  material: { id: string; name: string; e_mpa: number; nu: number; strength_mpa: number; strength_kind: "yield" | "tensile" };
  mesh: { vertices: number; elements: number; dofs: number; element: string; size_mm: number };
  results: FeaNumbers;
  surface: { positions: string; indices: string; von_mises: string; displacement: string; count: number };
  deform_scale: number;
  notes: string[];
  timing_ms: { mesh: number; solve: number; total: number };
  cases?: FeaCaseResult[];
  envelope?: FeaEnvelope;
}
/** A second load on the same faces that the part must also carry on its own. */
export interface FeaExtraCase { force_n: number; direction: LoadDir }

export interface ModalMode {
  index: number; frequency_hz: number; period_ms: number;
  /** share of the mode's motion along x, y, z (adds up to 1) */
  motion: [number, number, number];
  /** effective modal mass per direction, as a fraction of the part's mass */
  effective_mass_fraction: [number, number, number];
  residual: number;
  /** surface displacements, scaled to a largest value of 1 */
  displacement: string;
}
export interface ModalResult {
  component: string;
  material: { id: string; name: string; e_mpa: number; nu: number; density: number };
  mesh: { vertices: number; elements: number; dofs: number; element: string; size_mm: number };
  mass_g: number; free: boolean; rigid_body_modes: number;
  modes: ModalMode[];
  surface: { positions: string; indices: string; count: number };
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
