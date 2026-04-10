import { motion } from "framer-motion"

const LOCATIONS = [
  { id: "aortic area", label: "Aortic", abbr: "AO", cx: 108, cy: 72, desc: "Right 2nd intercostal space" },
  { id: "pulmonic area", label: "Pulmonic", abbr: "PU", cx: 152, cy: 72, desc: "Left 2nd intercostal space" },
  { id: "erb's point", label: "Erb's Point", abbr: "EP", cx: 144, cy: 102, desc: "Left 3rd intercostal space" },
  { id: "tricuspid area", label: "Tricuspid", abbr: "TR", cx: 130, cy: 138, desc: "Left lower sternal border" },
  { id: "mitral area", label: "Mitral", abbr: "MI", cx: 158, cy: 156, desc: "Left 5th intercostal space" },
  { id: "left lung base", label: "L Lung Base", abbr: "LB", cx: 176, cy: 115, desc: "Left posterior base" },
  { id: "right lung base", label: "R Lung Base", abbr: "RB", cx: 84, cy: 115, desc: "Right posterior base" },
]

function ChestDiagram({ selected, onSelect }) {
  return (
    <svg viewBox="0 0 260 210" className="alp-svg" aria-label="Chest auscultation locations">
      {/* Torso outline */}
      <path
        d="M130,12 C100,12 72,20 60,40 C48,60 42,85 40,110 C38,140 40,170 45,195 L215,195 C220,170 222,140 220,110 C218,85 212,60 200,40 C188,20 160,12 130,12Z"
        fill="var(--bg-input)"
        stroke="var(--border)"
        strokeWidth="1.5"
      />
      {/* Sternum line */}
      <line x1="130" y1="35" x2="130" y2="170" stroke="var(--border)" strokeWidth="1" strokeDasharray="4 3" opacity="0.5" />
      {/* Rib hints */}
      {[60, 80, 100, 120, 145].map((y, i) => (
        <path
          key={i}
          d={`M${95 - i * 2},${y} Q130,${y + 8} ${165 + i * 2},${y}`}
          fill="none"
          stroke="var(--border)"
          strokeWidth="0.7"
          opacity="0.3"
        />
      ))}
      {/* Hotspots */}
      {LOCATIONS.map((loc) => {
        const isActive = selected === loc.id
        return (
          <g key={loc.id} onClick={() => onSelect(loc.id)} style={{ cursor: "pointer" }}>
            {/* Pulse ring on active */}
            {isActive && (
              <motion.circle
                cx={loc.cx} cy={loc.cy} r={14}
                fill="none"
                stroke="var(--accent)"
                strokeWidth="1.5"
                initial={{ r: 8, opacity: 0.8 }}
                animate={{ r: 16, opacity: 0 }}
                transition={{ duration: 1.2, repeat: Infinity }}
              />
            )}
            <circle
              cx={loc.cx} cy={loc.cy}
              r={isActive ? 10 : 7}
              fill={isActive ? "var(--accent)" : "var(--bg-card)"}
              stroke={isActive ? "var(--accent)" : "var(--text-muted)"}
              strokeWidth={isActive ? 2 : 1.2}
              style={{ transition: "all 0.2s" }}
            />
            <text
              x={loc.cx} y={loc.cy + (isActive ? 1 : 0.5)}
              textAnchor="middle" dominantBaseline="central"
              fontSize={isActive ? "7" : "6"}
              fontWeight="700"
              fill={isActive ? "#faf9f5" : "var(--text-muted)"}
              style={{ pointerEvents: "none", fontFamily: "var(--font-sans)" }}
            >
              {loc.abbr}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

export default function AuscultationLocationPicker({ value, onChange }) {
  const active = LOCATIONS.find((l) => l.id === value)

  return (
    <div className="alp">
      <div className="alp-diagram">
        <ChestDiagram selected={value} onSelect={onChange} />
      </div>
      <div className="alp-info">
        {active ? (
          <motion.div
            key={active.id}
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            className="alp-selected"
          >
            <span className="alp-selected-dot" />
            <div>
              <span className="alp-selected-name">{active.label}</span>
              <span className="alp-selected-desc">{active.desc}</span>
            </div>
          </motion.div>
        ) : (
          <span className="alp-hint">Tap a location on the diagram</span>
        )}
      </div>
    </div>
  )
}

export { LOCATIONS }
