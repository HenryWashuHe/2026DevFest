import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { ChevronDown, Microscope } from "lucide-react"

function extractKeyPoints(summary) {
  if (!summary) return []

  const sentences = summary
    .split(/(?<=[.!])\s+/)
    .map(s => s.trim())
    .filter(s => s.length > 10)

  const points = []
  const keyPatterns = [
    { regex: /significant|important|notable/i, tag: "Key Finding" },
    { regex: /discrepancy|conflict|inconsisten/i, tag: "Discrepancy" },
    { regex: /suggest|indicat/i, tag: "Interpretation" },
    { regex: /murmur|abnormal|irregular/i, tag: "Abnormality" },
    { regex: /normal|excellent|good quality/i, tag: "Normal" },
    { regex: /artifact|noise/i, tag: "Artifact" },
    { regex: /recommend|should|follow/i, tag: "Action" },
  ]

  for (const sentence of sentences) {
    const matched = keyPatterns.find(p => p.regex.test(sentence))
    if (matched) {
      points.push({ text: sentence, tag: matched.tag })
    }
  }

  // If we didn't match enough, take first 3 sentences
  if (points.length < 2) {
    return sentences.slice(0, 3).map(s => ({ text: s, tag: "Finding" }))
  }

  return points.slice(0, 5)
}

const TAG_COLORS = {
  "Key Finding": { bg: "var(--accent-light)", color: "var(--accent)" },
  "Discrepancy": { bg: "var(--warning-light)", color: "var(--warning)" },
  "Interpretation": { bg: "rgba(139,92,246,0.1)", color: "#8b5cf6" },
  "Abnormality": { bg: "var(--danger-light)", color: "var(--danger)" },
  "Normal": { bg: "var(--success-light)", color: "var(--success)" },
  "Artifact": { bg: "var(--warning-light)", color: "var(--warning)" },
  "Action": { bg: "var(--accent-light)", color: "var(--accent)" },
  "Finding": { bg: "var(--bg-input)", color: "var(--text-muted)" },
}

export default function AnalystSummary({ summary }) {
  const [expanded, setExpanded] = useState(false)
  const points = extractKeyPoints(summary)

  if (!summary || points.length === 0) return null

  return (
    <div className="as-wrap">
      {/* Key points as digestible cards */}
      <div className="as-points">
        {points.map((point, i) => {
          const tagStyle = TAG_COLORS[point.tag] || TAG_COLORS.Finding
          return (
            <motion.div
              key={i}
              className="as-point"
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.06 }}
            >
              <span className="as-tag" style={{ background: tagStyle.bg, color: tagStyle.color }}>
                {point.tag}
              </span>
              <span className="as-text">{point.text}</span>
            </motion.div>
          )
        })}
      </div>

      {/* Expand to see full text */}
      <button
        className="as-expand-btn"
        onClick={() => setExpanded(!expanded)}
        type="button"
      >
        <Microscope size={12} />
        <span>{expanded ? "Hide full analysis" : "View full analysis"}</span>
        <motion.div animate={{ rotate: expanded ? 180 : 0 }} transition={{ duration: 0.2 }}>
          <ChevronDown size={12} />
        </motion.div>
      </button>

      <AnimatePresence>
        {expanded && (
          <motion.div
            className="as-full-text"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
          >
            <p>{summary}</p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
