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
  { key: "height", label: "Height", hint: "Top of head to sole", baseCm: 174.77, cmPerUnit: 14.35, minWeight: -1.5, maxWeight: 2, minCm: 155, maxCm: 200 },
  { key: "shoulders", label: "Shoulders", hint: "Width across the shoulders", baseCm: 45.74, cmPerUnit: 7.889, minWeight: -2, maxWeight: 2, minCm: 35, maxCm: 58 },
  { key: "bust", label: "Bust", hint: "Around the fullest part of the chest", baseCm: 81.16, cmPerUnit: 16.412, minWeight: -2, maxWeight: 2, minCm: 65, maxCm: 114 },
  { key: "waist", label: "Waist", hint: "Around the narrowest part", baseCm: 60.84, cmPerUnit: 15.193, minWeight: -2, maxWeight: 3, minCm: 50, maxCm: 105 },
  { key: "hips", label: "Hips", hint: "Around the fullest part of the hips", baseCm: 96.4, cmPerUnit: 24.042, minWeight: -2, maxWeight: 2, minCm: 75, maxCm: 140 },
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
  { name: "Tall", values: { height: 182, shoulders: 46, bust: 86, waist: 66, hips: 98 } },
];

const specByKey = Object.fromEntries(MEASUREMENTS.map((m) => [m.key, m])) as Record<MeasurementKey, MeasurementSpec>;

/** Converts a measurement in cm to the morph target weight for that key. */
export function cmToWeight(key: MeasurementKey, cm: number): number {
  const s = specByKey[key];
  const w = (cm - s.baseCm) / s.cmPerUnit;
  return Math.min(s.maxWeight, Math.max(s.minWeight, w));
}

/** Builds a morphTargetInfluences array matching a mesh's morphTargetDictionary. */
export function influencesFor(
  dictionary: Record<string, number> | undefined,
  values: Measurements,
): number[] {
  if (!dictionary) return [];
  const out = new Array<number>(Object.keys(dictionary).length).fill(0);
  for (const [name, index] of Object.entries(dictionary)) {
    if (name in specByKey) out[index] = cmToWeight(name as MeasurementKey, values[name as MeasurementKey]);
  }
  return out;
}
