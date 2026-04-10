import { motion } from "framer-motion"

const LABELS = {
  normal: { color: "var(--success)", bg: "var(--success-light)", label: "Normal" },
  murmur: { color: "var(--danger)", bg: "var(--danger-light)", label: "Murmur" },
  abnormal: { color: "var(--danger)", bg: "var(--danger-light)", label: "Abnormal" },
  extrastole: { color: "var(--warning)", bg: "var(--warning-light)", label: "Extrastole" },
  artifact: { color: "var(--text-muted)", bg: "var(--bg-input)", label: "Artifact" },
}

export default function ClassifierBar({ classifierResult }) {
  if (!classifierResult) return null

  if (classifierResult.error) {
    return (
      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", padding: "12px 0" }}>
        Classifier unavailable: {classifierResult.error}
      </div>
    )
  }

  const probabilities = classifierResult.probabilities || {}
  const prediction = classifierResult.prediction || "unknown"
  const confidence = classifierResult.confidence || "N/A"
  const accuracy = classifierResult.model_accuracy || "N/A"

  const entries = Object.entries(probabilities).sort(([, a], [, b]) => b - a)
  if (entries.length === 0) {
    return (
      <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", padding: "12px 0" }}>
        No classifier data available
      </div>
    )
  }

  return (
    <div style={{ marginBottom: 16 }}>
      <div style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        marginBottom: 10,
      }}>
        <span style={{
          fontSize: "0.75rem",
          fontWeight: 600,
          color: "var(--text-muted)",
          textTransform: "uppercase",
          letterSpacing: "0.05em",
        }}>
          CNN Classifier (PhysioNet-trained)
        </span>
        <span style={{
          fontSize: "0.65rem",
          color: "var(--text-muted)",
        }}>
          Model accuracy: {accuracy}
        </span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {entries.map(([label, prob]) => {
          const style = LABELS[label] || LABELS.artifact
          const pct = (prob * 100).toFixed(1)
          const isPrediction = label === prediction

          return (
            <div key={label} style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <span style={{
                width: 72,
                fontSize: "0.75rem",
                fontWeight: isPrediction ? 700 : 400,
                color: isPrediction ? style.color : "var(--text-secondary)",
                textAlign: "right",
              }}>
                {style.label}
              </span>
              <div style={{
                flex: 1,
                height: 6,
                background: "var(--bg-input)",
                borderRadius: 3,
                overflow: "hidden",
              }}>
                <motion.div
                  initial={{ width: "0%" }}
                  animate={{ width: `${pct}%` }}
                  transition={{ duration: 0.6, ease: "easeOut", delay: 0.1 }}
                  style={{
                    height: "100%",
                    background: isPrediction ? style.color : "var(--border)",
                    borderRadius: 3,
                  }}
                />
              </div>
              <span style={{
                width: 42,
                fontSize: "0.7rem",
                fontWeight: isPrediction ? 700 : 400,
                color: isPrediction ? style.color : "var(--text-muted)",
                fontVariantNumeric: "tabular-nums",
              }}>
                {pct}%
              </span>
            </div>
          )
        })}
      </div>

      {prediction !== "unknown" && (
        <div style={{
          marginTop: 8,
          fontSize: "0.75rem",
          color: "var(--text-secondary)",
        }}>
          Prediction: <strong style={{ color: LABELS[prediction]?.color || "var(--text)" }}>{prediction}</strong>
          {" "}({confidence} confidence)
        </div>
      )}
    </div>
  )
}
