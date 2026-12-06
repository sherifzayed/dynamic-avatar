# Blender source

The working file is `mannequin_parametric.blend` (kept outside git, in `drive/projects/tatreez-avatar/`).
These scripts are copies of the text blocks saved inside that file.

- `avatar_tools.py`: helpers (torso girth by slicing the mesh at a height, convex-hull tape length).
- `avatar_build.py`: rebuilds the measurement shape keys (`bust`, `waist`, `hips`, `shoulders`, `height`) from the Basis shape.
- `avatar_measure.py`: measures height, shoulder width and bust/waist/hip girths for any mix of shape keys.

In Blender, select the `Avatar` empty and edit `height_cm`, `shoulders_cm`, `bust_cm`, `waist_cm`, `hips_cm` under
Object Properties > Custom Properties. Drivers turn each value into a shape key weight.

## After changing shape keys

1. Run `avatar_build.py` (call `build()`), then measure each key at weight 1 with `avatar_measure.py`.
2. Update the driver Generator coefficients and `src/measurements.ts` (`baseCm`, `cmPerUnit`).
3. Export: File > Export > glTF (.glb), selection = `Avatar`, `mannequin_rig`, `mannequin_body`, `head_egg`,
   with Shape Keys and Skinning on and Animation off. Replace `public/mannequin.glb`.

## Joint-aware height and the fitted thobe (headless Blender)

These run with Blender's Python module (`pip install bpy`) or inside Blender, with this folder on `sys.path`:

- `avatar_lib.py`: segment-based height (lengthens bones between joints), joint mask for girth shapes, measuring and rendering helpers.
- `build_height.py`: rebuilds the `height` key on the body and head, applies the joint mask to bust/waist/hips, and writes the calibration (base cm and cm per unit, including cross effects) used in `src/measurements.ts`.
- `fit_thobe_first_pass.py` then `fit_thobe.py`: transfer the body's shape keys onto an imported thobe and relax collisions.

In the .blend, the thobe's shape keys are driven by the same `Avatar` custom properties as the body.
