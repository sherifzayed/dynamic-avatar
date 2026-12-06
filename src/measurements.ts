/**
 * Calibration for the morph targets baked into /public/mannequin.glb.
 *
 * Each morph target was built in Blender so that its weight changes one
 * tape measurement linearly:  weight = (cm - baseCm) / cmPerUnit.
 * The numbers come from measuring the mesh in Blender (see blender/README.md).
 * If the GLB is re-exported with different shape keys, update them here.
 */
export type MeasurementKey = "height" | "shoulders" | "bust" | "waist" | "hips";

export interface MeasurementSpec {
  key: MeasurementKey;
  label: string;
  hint: string;
  /** Measurement of the unmodified mannequin, in cm. */
  baseCm: number;
  /** How many cm one unit of morph weight adds. */
  cmPerUnit: number;
  /** Weight limits the shape key was authored for (Blender slider range). */
  minWeight: number;
  maxWeight: number;
  /** Slider range shown in the UI, in cm. Kept inside the weight limits. */
  minCm: number;
  maxCm: number;
}

export const MEASUREMENTS: MeasurementSpec[] = [
  { key: "height", label: "Height", hint: "Top of head to the floor", baseCm: 182.07, cmPerUnit: 9.176, minWeight: -3, maxWeight: 2.5, minCm: 155, maxCm: 200 },
  { key: "shoulders", label: "Shoulders", hint: "Width across the shoulders", baseCm: 45.74, cmPerUnit: 7.889, minWeight: -2, maxWeight: 2, minCm: 35, maxCm: 58 },
  { key: "bust", label: "Bust", hint: "Around the fullest part of the chest", baseCm: 81.16, cmPerUnit: 16.092, minWeight: -1.2, maxWeight: 2.2, minCm: 65, maxCm: 114 },
  { key: "waist", label: "Waist", hint: "Around the narrowest part", baseCm: 60.84, cmPerUnit: 14.799, minWeight: -0.8, maxWeight: 3, minCm: 50, maxCm: 105 },
  { key: "hips", label: "Hips", hint: "Around the fullest part of the hips", baseCm: 96.4, cmPerUnit: 21.992, minWeight: -1.1, maxWeight: 2.1, minCm: 75, maxCm: 140 },
];

export type Measurements = Record<MeasurementKey, number>;

export const DEFAULT_MEASUREMENTS: Measurements = Object.fromEntries(
  MEASUREMENTS.map((m) => [m.key, Math.round(m.baseCm * 10) / 10]),
) as Measurements;

export const PRESETS: { name: string; values: Measurements }[] = [
  { name: "Default", values: DEFAULT_MEASUREMENTS },
  { name: "Petite", values: { height: 158, shoulders: 40, bust: 82, waist: 66, hips: 92 } },
  { name: "Medium", values: { height: 165, shoulders: 42, bust: 92, waist: 76, hips: 102 } },
  { name: "Large", values: { height: 168, shoulders: 44, bust: 106, waist: 92, hips: 118 } },
  { name: "Tall", values: { height: 185, shoulders: 46, bust: 86, waist: 66, hips: 98 } },
];

const specByKey = Object.fromEntries(MEASUREMENTS.map((m) => [m.key, m])) as Record<MeasurementKey, MeasurementSpec>;

/**
 * Side effects between morph targets, measured in Blender: CROSS[key][m] is how
 * many cm one unit of `key` adds to measurement `m` (besides its own cmPerUnit).
 * The waist shape also thickens the upper arms, which widens the shoulders,
 * and a longer spine slightly loosens the bust line.
 */
const CROSS: Partial<Record<MeasurementKey, Partial<Record<MeasurementKey, number>>>> = {
  height: { bust: -0.247 },
  bust: { waist: 0.278 },
  waist: { shoulders: 2.414, bust: 0.043, hips: 0.053 },
  hips: { waist: 0.045 },
};

const KEYS = MEASUREMENTS.map((m) => m.key);

/**
 * Solves for the morph weights that produce the requested measurements,
 * accounting for the cross effects above, then clamps each weight to the
 * range its shape key was authored for.
 */
export function solveWeights(values: Measurements): Record<MeasurementKey, number> {
  const n = KEYS.length;
  // A[row = measurement][col = key]
  const A = KEYS.map((m) =>
    KEYS.map((k) => (k === m ? specByKey[k].cmPerUnit : CROSS[k]?.[m] ?? 0)),
  );
  const b = KEYS.map((m) => values[m] - specByKey[m].baseCm);
  // Gaussian elimination with partial pivoting (5x5).
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
    [A[c], A[p]] = [A[p], A[c]];
    [b[c], b[p]] = [b[p], b[c]];
    for (let r = c + 1; r < n; r++) {
      const f = A[r][c] / A[c][c];
      for (let k = c; k < n; k++) A[r][k] -= f * A[c][k];
      b[r] -= f * b[c];
    }
  }
  const x = new Array<number>(n).fill(0);
  for (let r = n - 1; r >= 0; r--) {
    let sum = b[r];
    for (let k = r + 1; k < n; k++) sum -= A[r][k] * x[k];
    x[r] = sum / A[r][r];
  }
  return Object.fromEntries(
    KEYS.map((k, i) => {
      const s = specByKey[k];
      return [k, Math.min(s.maxWeight, Math.max(s.minWeight, x[i]))];
    }),
  ) as Record<MeasurementKey, number>;
}

/** Builds a morphTargetInfluences array matching a mesh's morphTargetDictionary. */
export function influencesFor(
  dictionary: Record<string, number> | undefined,
  values: Measurements,
): number[] {
  if (!dictionary) return [];
  const weights = solveWeights(values);
  const out = new Array<number>(Object.keys(dictionary).length).fill(0);
  for (const [name, index] of Object.entries(dictionary)) {
    if (name in weights) out[index] = weights[name as MeasurementKey];
  }
  return out;
}
