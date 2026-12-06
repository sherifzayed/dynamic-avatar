import { ContactShadows, OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { Suspense, useState } from "react";
import { Mannequin } from "./Mannequin";
import { MeasurementPanel } from "./MeasurementPanel";
import { Thobe } from "./Thobe";
import { DEFAULT_MEASUREMENTS, type Measurements } from "./measurements";

export default function App() {
  const [measurements, setMeasurements] = useState<Measurements>(DEFAULT_MEASUREMENTS);
  const [showThobe, setShowThobe] = useState(true);

  return (
    <div className="layout">
      <div className="stage">
        <Canvas shadows camera={{ position: [0, 1.1, 3.4], fov: 35 }} dpr={[1, 2]}>
          <color attach="background" args={["#f3f0eb"]} />
          <hemisphereLight args={["#ffffff", "#d8cfc4", 1.2]} />
          <directionalLight position={[2.5, 4, 3]} intensity={2.2} castShadow shadow-mapSize={[2048, 2048]} />
          <directionalLight position={[-3, 2, -2]} intensity={0.6} />
          <Suspense fallback={null}>
            <Mannequin measurements={measurements} />
            {showThobe && <Thobe measurements={measurements} />}
          </Suspense>
          <ContactShadows position={[0, 0.001, 0]} opacity={0.35} scale={3} blur={2.5} far={2} />
          <OrbitControls target={[0, 0.95, 0]} minDistance={1.2} maxDistance={6} enablePan={false} />
        </Canvas>
      </div>
      <MeasurementPanel
        values={measurements}
        onChange={setMeasurements}
        showThobe={showThobe}
        onShowThobeChange={setShowThobe}
      />
    </div>
  );
}
