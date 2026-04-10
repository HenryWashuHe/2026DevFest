import { motion } from "framer-motion"
import { Activity, Heart, Wind, Volume2, Clock, Gauge } from "lucide-react"

const METRIC_CONFIG = {
  heart_rate: { icon: Heart, label: "Heart Rate", unit: "bpm", color: "var(--danger)" },
  rhythm_regularity: { icon: Activity, label: "Rhythm", unit: "", color: "var(--accent)" },
  s1_s2_ratio: { icon: Volume2, label: "S1/S2 Ratio", unit: "", color: "var(--warning)" },
  systolic_hf_ratio: { icon: Wind, label: "Systolic HF", unit: "", color: "var(--accent)" },
  spectral_centroid: { icon: Gauge, label: "Spectral Centroid", unit: "Hz", color: "var(--text-muted)" },
  snr: { icon: Volume2, label: "Signal Quality", unit: "dB", color: "var(--success)" },
  systolic_energy: { icon: Heart, label: "Systolic Energy", unit: "", color: "var(--danger)" },
  duration_ratio: { icon: Clock, label: "Sys/Dia Ratio", unit: "", color: "var(--warning)" },
}

function extractMetrics(findings) {
  if (!findings) return []

  const metrics = []

  // Stringify everything to search broadly
  const allText = JSON.stringify(findings)

  const patterns = [
    { key: "heart_rate", regex: /(?:heart[_\s]?rate|measured[_\s]?HR|HR)[:\s=]*([\d.]+)/i },
    { key: "rhythm_regularity", regex: /(?:rhythm[_\s]?regularity|regularity[_\s]?score)[:\s=]*([\d.]+)/i },
    { key: "s1_s2_ratio", regex: /S1[/\\]S2[_\s]?(?:ratio|Ratio)[:\s=]*([\d.]+)/i },
    { key: "systolic_hf_ratio", regex: /(?:systolic[_\s]?HF[_\s]?(?:ratio|energy)|HF[_\s]?ratio)[:\s=]*([\d.]+)/i },
    { key: "spectral_centroid", regex: /(?:spectral[_\s]?centroid|global[_\s]?spectral[_\s]?centroid)[:\s=]*([\d.]+)/i },
    { key: "snr", regex: /SNR[:\s=]*([\d.]+)/i },
    { key: "systolic_energy", regex: /(?:systolic[_\s]?energy[_\s]?ratio)[:\s=]*([\d.]+)/i },
    { key: "duration_ratio", regex: /(?:systolic[/\\]diastolic[_\s]?duration[_\s]?ratio|sys[/\\]dia[_\s]?ratio)[:\s=]*([\d.]+)/i },
  ]

  for (const { key, regex } of patterns) {
    const match = allText.match(regex)
    if (match) {
      const val = parseFloat(match[1])
      if (isNaN(val)) continue
      const cfg = METRIC_CONFIG[key]
      metrics.push({
        ...cfg,
        value: formatValue(key, val),
        raw: val,
        key,
      })
    }
  }

  // Also extract from structured fields if present
  if (findings.measured_heart_rate_bpm && !metrics.find(m => m.key === "heart_rate")) {
    const val = parseFloat(findings.measured_heart_rate_bpm)
    if (!isNaN(val) && val > 0) {
      metrics.push({ ...METRIC_CONFIG.heart_rate, value: Math.round(val).toString(), raw: val, key: "heart_rate" })
    }
  }
  if (findings.rhythm_regularity_score && !metrics.find(m => m.key === "rhythm_regularity")) {
    const val = parseFloat(findings.rhythm_regularity_score)
    if (!isNaN(val)) {
      metrics.push({ ...METRIC_CONFIG.rhythm_regularity, value: val.toFixed(2), raw: val, key: "rhythm_regularity" })
    }
  }

  // Extract from sound_quality field (e.g. "good (Grade A, SNR 17.7 dB)")
  if (findings.sound_quality && !metrics.find(m => m.key === "snr")) {
    const snrMatch = findings.sound_quality.match(/([\d.]+)\s*dB/i)
    if (snrMatch) {
      const val = parseFloat(snrMatch[1])
      metrics.push({ ...METRIC_CONFIG.snr, value: val.toFixed(1), raw: val, key: "snr" })
    }
  }

  return metrics.slice(0, 6)
}

function formatValue(key, val) {
  if (key === "heart_rate") return Math.round(val).toString()
  if (key === "spectral_centroid") return Math.round(val).toString()
  if (key === "systolic_energy") return val.toFixed(2)
  return val.toFixed(2)
}

function getStatus(key, value) {
  const v = parseFloat(value)
  if (isNaN(v)) return "normal"
  const checks = {
    heart_rate: v >= 60 && v <= 100 ? "normal" : v >= 50 && v <= 110 ? "warning" : "critical",
    rhythm_regularity: v >= 0.85 ? "normal" : v >= 0.7 ? "warning" : "critical",
    s1_s2_ratio: v >= 0.5 && v <= 2.0 ? "normal" : v >= 0.2 ? "warning" : "critical",
    systolic_hf_ratio: v <= 0.1 ? "normal" : v <= 0.2 ? "warning" : "critical",
    snr: v >= 15 ? "normal" : v >= 10 ? "warning" : "critical",
    systolic_energy: v <= 0.6 ? "normal" : v <= 0.8 ? "warning" : "critical",
    duration_ratio: v <= 0.7 ? "normal" : v <= 0.85 ? "warning" : "critical",
    spectral_centroid: "normal",
  }
  return checks[key] || "normal"
}

const STATUS_COLORS = {
  normal: { bg: "var(--success-light)", border: "var(--success)", text: "var(--success)" },
  warning: { bg: "var(--warning-light)", border: "var(--warning)", text: "var(--warning)" },
  critical: { bg: "var(--danger-light)", border: "var(--danger)", text: "var(--danger)" },
}

export default function KeyMetrics({ analystFindings }) {
  const metrics = extractMetrics(analystFindings)

  if (metrics.length === 0) return null

  return (
    <div className="km-grid">
      {metrics.map((metric, i) => {
        const status = getStatus(metric.key, metric.value)
        const colors = STATUS_COLORS[status]
        const Icon = metric.icon

        return (
          <motion.div
            key={metric.key}
            className="km-card"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.05 }}
            style={{ borderLeftColor: colors.border }}
          >
            <div className="km-card-top">
              <Icon size={14} color={colors.text} />
              <span className="km-label">{metric.label}</span>
            </div>
            <div className="km-value" style={{ color: colors.text }}>
              {metric.value}
              {metric.unit && <span className="km-unit">{metric.unit}</span>}
            </div>
            {status !== "normal" && (
              <span className="km-status" style={{ background: colors.bg, color: colors.text }}>
                {status === "critical" ? "Abnormal" : "Borderline"}
              </span>
            )}
          </motion.div>
        )
      })}
    </div>
  )
}
