import { motion } from "framer-motion"

const LEVELS = {
  high: { color: "var(--success)", percent: 90, label: "High" },
  moderate: { color: "var(--warning)", percent: 60, label: "Moderate" },
  low: { color: "var(--danger)", percent: 30, label: "Low" },
}

export default function ConfidenceMeter({ level, round }) {
  const normalized = (level || "low").toLowerCase()
  const config = LEVELS[normalized] || LEVELS.low

  return (
    <div style={{
      display: "flex",
      alignItems: "center",
      gap: 12,
      padding: "12px 16px",
      background: "var(--bg-input)",
      borderRadius: 8,
      marginBottom: 16,
    }}>
      {/* Circular gauge */}
      <div style={{ position: "relative", width: 48, height: 48, flexShrink: 0 }}>
        <svg width="48" height="48" viewBox="0 0 48 48">
          <circle
            cx="24" cy="24" r="20"
            fill="none" stroke="var(--border)" strokeWidth="3"
          />
          <motion.circle
            cx="24" cy="24" r="20"
            fill="none" stroke={config.color} strokeWidth="3"
            strokeLinecap="round"
            strokeDasharray={`${2 * Math.PI * 20}`}
            initial={{ strokeDashoffset: 2 * Math.PI * 20 }}
            animate={{
              strokeDashoffset: 2 * Math.PI * 20 * (1 - config.percent / 100),
            }}
            transition={{ duration: 0.8, ease: "easeOut" }}
            style={{ transform: "rotate(-90deg)", transformOrigin: "center" }}
          />
        </svg>
        <span style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: "0.65rem",
          fontWeight: 700,
          color: config.color,
        }}>
          {config.percent}%
        </span>
      </div>

      <div>
        <div style={{
          fontSize: "0.85rem",
          fontWeight: 600,
          color: config.color,
        }}>
          {config.label} Confidence
        </div>
        <div style={{
          fontSize: "0.7rem",
          color: "var(--text-muted)",
        }}>
          Round {round} analysis
        </div>
      </div>
    </div>
  )
}
