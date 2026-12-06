import { useGLTF } from "@react-three/drei";
import { useMemo } from "react";
import type { Mesh } from "three";
import { influencesFor, type Measurements } from "./measurements";

const MODEL_URL = "/thobe.glb";

/**
 * A tatreez-3d thobe fitted to the mannequin. It carries the same morph
 * targets as the body (height, shoulders, bust, waist, hips), baked in Blender
 * from the body's shapes, so the same measurements resize it.
 * Mesh names (front, back, ...) are kept from the editor model.
 */
export function Thobe({ measurements }: { measurements: Measurements }) {
  const { nodes } = useGLTF(MODEL_URL);
  const meshes = useMemo(
    () => Object.values(nodes).filter((n): n is Mesh => (n as Mesh).isMesh),
    [nodes],
  );

  return (
    <group dispose={null}>
      {meshes.map((m) => (
        <ThobePiece key={m.uuid} mesh={m} measurements={measurements} />
      ))}
    </group>
  );
}

function ThobePiece({ mesh, measurements }: { mesh: Mesh; measurements: Measurements }) {
  const influences = useMemo(
    () => influencesFor(mesh.morphTargetDictionary, measurements),
    [mesh.morphTargetDictionary, measurements],
  );
  return (
    <mesh
      name={mesh.name}
      geometry={mesh.geometry}
      material={mesh.material}
      position={mesh.position}
      quaternion={mesh.quaternion}
      scale={mesh.scale}
      morphTargetDictionary={mesh.morphTargetDictionary}
      morphTargetInfluences={influences}
      castShadow
      receiveShadow
    />
  );
}

useGLTF.preload(MODEL_URL);
