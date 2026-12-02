# Tatreez Avatar

A parametric, faceless mannequin for 3D Tatreez, driven by tape measurements in centimetres.
Built with Vite, React 19 and React Three Fiber.

```bash
npm install
npm run dev      # http://localhost:5173
npm run build
```

## How it works

`public/mannequin.glb` holds one skinned mannequin with five morph targets: `height`, `shoulders`, `bust`, `waist`
and `hips`. Each morph target changes one measurement linearly, so a value in cm converts to a weight with

```
weight = (cm - baseCm) / cmPerUnit
```

The calibration lives in [`src/measurements.ts`](src/measurements.ts). [`src/Mannequin.tsx`](src/Mannequin.tsx)
turns the measurements into `morphTargetInfluences` on the body and head, and
[`src/MeasurementPanel.tsx`](src/MeasurementPanel.tsx) is the slider UI.

To use the mannequin elsewhere (for example in the 3D Tatreez editor), copy `public/mannequin.glb`,
`src/measurements.ts` and `src/Mannequin.tsx`, and pass `measurements` from your own state.

The default mannequin measures 174.8 cm tall, 45.7 cm shoulders, 81.2 cm bust, 60.8 cm waist and 96.4 cm hips.

See [`blender/README.md`](blender/README.md) for how the morph targets are built and re-exported.
