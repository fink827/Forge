export type ParamKind = "float" | "int" | "bool" | "enum";
export type ParamValue = number | boolean | string;

export interface ParamDef {
  name: string; label: string; kind: ParamKind; default: ParamValue;
  min: number | null; max: number | null; unit: string; group: string;
  description: string; options: string[];
}
export interface Spec {
  spec_version: number; template: string; name: string; material: string; units: string;
  params: Record<string, ParamValue>; features: Record<string, unknown>[];
}
export interface TemplateDef {
  id: string; name: string; description: string; category: string; default_material: string;
  example_prompt: string; params: ParamDef[]; default_spec: Spec;
}
export interface Material {
  id: string; name: string; density: number; process: string; tensile_mpa: number; color: string;
  max_temp_c: number; note: string;
}
export interface FaceInfo {
  id: number; type: string; area: number; center: number[]; radius?: number; axis?: number[]; normal?: number[];
  /** feature-tree node that created this face (from build-history attribution) */
  feature?: string;
}
export interface MeshData {
  positions: string; indices: string; edges: string; vertex_count: number; triangle_count: number;
  face_ranges: [number, number][]; faces: FaceInfo[];
}
export interface BuildComponent { name: string; material: string; color: string; mesh: MeshData }
export interface Check {
  id: string; title: string; status: "pass" | "warn" | "fail" | "info"; detail: string; formula: string;
  kind: "geometric" | "estimate" | "rule";
}
export interface ComponentAnalysis {
  name: string; material: string; material_name: string; density: number; volume_mm3: number;
  area_mm2: number; mass_g: number; bbox: { min: number[]; max: number[]; size: number[] };
  center_of_mass: number[]; faces: number; edges: number; mesh_volume_error_pct: number; quantity: number;
}
export interface Orientation {
  orientation: string; up: number[]; overhang_area: number; contact_area: number; height: number;
  score: number; stable: boolean;
}
export interface Analysis {
  units: string; material: Material;
  components: ComponentAnalysis[];
  totals: { volume_mm3: number; mass_g: number; area_mm2: number; bbox_size: number[]; bbox: { min: number[]; max: number[] } };
  wall_thickness: { min: number; p05: number; median: number; samples: number; thin_points: number[][] } | null;
  min_cylinder_diameter: number | null;
  orientations: Orientation[];
  fdm: { assumptions: string; formula: string; used_volume_mm3: number; filament_length_m: number; filament_mass_g: number } | null;
  cnc: { assumptions: string; formula: string; stock_volume_mm3: number; removal_pct: number; stock_mass_g: number } | null;
  checks: Check[];
  derived: Record<string, string>;
}
export interface FeatureNode { name: string; type: string; detail: string; params: string[]; enabled: boolean }
export interface BomRow {
  item: number; part: string; qty: number; material: string; volume_cm3: number | ""; mass_g: number | "";
  size_mm: string; process: string;
}
export interface Build {
  bom?: BomRow[];
  spec: Spec; spec_hash: string; components: BuildComponent[]; analysis: Analysis;
  feature_tree: FeatureNode[]; timing_ms: Record<string, number>;
  kinematics?: { component: string; origin: number[]; axis: number[]; ratio: number }[];
}
export interface Version {
  id: string; project_id: string; parent_id: string | null; number: number; spec: Spec;
  summary: { volume_mm3: number; mass_g: number; bbox_size: number[]; material: string; template: string } | null;
  message: string; source: string; created_at: number;
}
export interface Change { param: string; label: string; from: ParamValue | null; to: ParamValue; unit?: string }
export interface Message {
  id: string; role: "user" | "assistant" | "system"; content: string; version_id: string | null;
  meta: {
    engine?: string; model?: string | null; action?: string; assumptions?: string[]; warnings?: string[];
    errors?: string[]; changes?: Change[]; attempts?: number; key_source?: "user" | "server" | null;
    load_n?: number; target_sf?: number; max_deflection_mm?: number;
  } | null;
  created_at: number;
  pending?: boolean;
}
export interface Project {
  id: string; name: string; created_at: number; updated_at: number; head_version_id: string | null;
  versions: Version[]; messages: Message[];
}
export interface ProjectSummary {
  id: string; name: string; updated_at: number; head_version_id: string | null; template: string | null;
  summary: Version["summary"]; versions: number;
}
export interface Health {
  status: string; cad: string; kernel: string; cadquery: string; fea?: boolean;
  llm: { configured: boolean; byok: boolean; model: string | null; mode: "llm" | "byok" | "rules" }; templates: number;
}
export interface SavedComponent { id: string; name: string; spec: Spec; summary: Version["summary"]; created_at: number }
export interface Views {
  [k: string]: { label: string; visible: [number, number][][]; hidden: [number, number][][]; bounds: number[]; note?: string };
}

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
