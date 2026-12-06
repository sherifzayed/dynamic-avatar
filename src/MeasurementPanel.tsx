import { MEASUREMENTS, PRESETS, type MeasurementKey, type Measurements } from "./measurements";

interface Props {
  values: Measurements;
  onChange: (next: Measurements) => void;
  showThobe: boolean;
  onShowThobeChange: (show: boolean) => void;
}

export function MeasurementPanel({ values, onChange, showThobe, onShowThobeChange }: Props) {
  const set = (key: MeasurementKey, raw: number) => {
    const spec = MEASUREMENTS.find((m) => m.key === key)!;
    if (Number.isNaN(raw)) return;
    const cm = Math.min(spec.maxCm, Math.max(spec.minCm, raw));
    onChange({ ...values, [key]: Math.round(cm * 10) / 10 });
  };

  return (
    <aside className="panel">
      <h1>Avatar measurements</h1>
      <p className="sub">All values in centimetres.</p>

      <label className="toggle">
        <input type="checkbox" checked={showThobe} onChange={(e) => onShowThobeChange(e.currentTarget.checked)} />
        Show thobe
      </label>

      <div className="presets">
        {PRESETS.map((p) => (
          <button key={p.name} type="button" onClick={() => onChange({ ...p.values })}>
            {p.name}
          </button>
        ))}
      </div>

      {MEASUREMENTS.map((m) => (
        <label key={m.key} className="row">
          <span className="name">
            {m.label}
            <small>{m.hint}</small>
          </span>
          <input
            type="range"
            min={m.minCm}
            max={m.maxCm}
            step={0.5}
            value={values[m.key]}
            onChange={(e) => set(m.key, e.currentTarget.valueAsNumber)}
          />
          <span className="num">
            <input
              type="number"
              min={m.minCm}
              max={m.maxCm}
              step={0.5}
              value={values[m.key]}
              onChange={(e) => set(m.key, e.currentTarget.valueAsNumber)}
            />
            cm
          </span>
        </label>
      ))}
    </aside>
  );
}
