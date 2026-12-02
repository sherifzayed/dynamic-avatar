import { useGLTF } from "@react-three/drei";
import { useMemo } from "react";
import type { Bone, MeshStandardMaterial, SkinnedMesh } from "three";
import type { GLTF } from "three-stdlib";
import { influencesFor, type Measurements } from "./measurements";

const MODEL_URL = "/mannequin.glb";

type GLTFResult = GLTF & {
  nodes: {
    mannequin_body: SkinnedMesh;
    head_egg: SkinnedMesh;
    Joint: Bone;
  };
  materials: {
    Mannequin: MeshStandardMaterial;
  };
};

interface MannequinProps {
  measurements: Measurements;
  color?: string;
}

/**
 * The parametric mannequin. Every measurement maps to one morph target, so
 * changing a slider only updates `morphTargetInfluences`; the skeleton and
 * geometry are shared and never rebuilt.
 */
export function Mannequin({ measurements, color = "#d9c9b4" }: MannequinProps) {
  const { nodes } = useGLTF(MODEL_URL) as unknown as GLTFResult;
  const body = nodes.mannequin_body;
  const head = nodes.head_egg;

  const bodyInfluences = useMemo(
    () => influencesFor(body.morphTargetDictionary, measurements),
    [body.morphTargetDictionary, measurements],
  );
  const headInfluences = useMemo(
    () => influencesFor(head.morphTargetDictionary, measurements),
    [head.morphTargetDictionary, measurements],
  );

  return (
    <group dispose={null}>
      {/* The bone hierarchy has to live in the scene graph for skinning. */}
      <primitive object={nodes.Joint} />
      <skinnedMesh
        name="mannequin_body"
        geometry={body.geometry}
        skeleton={body.skeleton}
        morphTargetDictionary={body.morphTargetDictionary}
        morphTargetInfluences={bodyInfluences}
        castShadow
        receiveShadow
      >
        <meshStandardMaterial color={color} roughness={0.45} metalness={0} />
      </skinnedMesh>
      <skinnedMesh
        name="head_egg"
        geometry={head.geometry}
        skeleton={head.skeleton}
        morphTargetDictionary={head.morphTargetDictionary}
        morphTargetInfluences={headInfluences}
        castShadow
      >
        <meshStandardMaterial color={color} roughness={0.45} metalness={0} />
      </skinnedMesh>
    </group>
  );
}

useGLTF.preload(MODEL_URL);
