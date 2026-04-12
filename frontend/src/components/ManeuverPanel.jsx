import { useRef, useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Zap, Upload, CheckCircle2, Loader2, ArrowRight, AlertCircle } from "lucide-react"
import AnnotatedSpectrogram from "./AnnotatedSpectrogram"

const PRIORITY_STYLES = {
  high: { label: "High value", color: "#c45050", bg: "rgba(196, 80, 80, 0.12)" },
  medium: { label: "Useful", color: "#c4993c", bg: "rgba(196, 153, 60, 0.12)" },
  low: { label: "Optional", color: "#5a9a6e", bg: "rgba(90, 154, 110, 0.12)" },
}

function ManeuverCard({ maneuver, selected, onSelect, disabled }) {
  const priority = PRIORITY_STYLES[(maneuver.priority || "medium").toLowerCase()] || PRIORITY_STYLES.medium
  return (
    <motion.button
      type="button"
      className={`mnv-card ${selected ? "selected" : ""}`}
      onClick={() => onSelect(maneuver)}
      disabled={disabled}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={disabled ? {} : { y: -2 }}
    >
      <div className="mnv-card-top">
        <span className="mnv-card-label">{maneuver.label}</span>
        <span className="mnv-card-priority" style={{ color: priority.color, background: priority.bg }}>
          {priority.label}
        </span>
      </div>
      {maneuver.location && (
        <div className="mnv-card-loc">
          <ArrowRight size={11} />
          <span>{maneuver.location}</span>
        </div>
      )}
      <p className="mnv-card-rationale">{maneuver.rationale}</p>
      {maneuver.discriminates_between?.length > 0 && (
        <div className="mnv-card-discriminates">
          {maneuver.discriminates_between.map((c, i) => (
            <span key={i} className="mnv-chip">{c}</span>
          ))}
        </div>
      )}
      {maneuver.listen_for && (
        <p className="mnv-card-listen">
          <strong>Listen for:</strong> {maneuver.listen_for}
        </p>
      )}
    </motion.button>
  )
}

function ComparisonPanel({ sessionId, maneuver, comparison, baselineSpectrogramUrl, baselineFindings, baselineAudioUrl, apiBase }) {
  const postSpectrogramUrl = `${apiBase}/api/maneuver/spectrogram/${sessionId}`
  const postAudioUrl = `${apiBase}/api/maneuver/audio/${sessionId}`
  const changes = comparison?.changes_observed || {}
  const updated = comparison?.updated_differential || []

  return (
    <motion.div
      className="mnv-comparison"
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
    >
      <div className="mnv-comparison-header">
        <CheckCircle2 size={16} color="var(--accent)" />
        <h3>Maneuver Comparison: {maneuver.label}</h3>
      </div>

      <div className="mnv-compare-grid">
        <div>
          <div className="mnv-compare-label">BASELINE</div>
          <AnnotatedSpectrogram
            spectrogramUrl={baselineSpectrogramUrl}
            findings={baselineFindings}
            audioUrl={baselineAudioUrl}
          />
        </div>
        <div>
          <div className="mnv-compare-label">POST–{maneuver.label.toUpperCase()}</div>
          <AnnotatedSpectrogram
            spectrogramUrl={postSpectrogramUrl}
            findings={null}
            audioUrl={postAudioUrl}
          />
        </div>
      </div>

      {(changes.murmur_intensity || changes.measured_delta || changes.visual_notes) && (
        <div className="mnv-changes">
          <h4>Changes observed</h4>
          {changes.murmur_intensity && (
            <div className="mnv-change-row">
              <span className="mnv-change-key">Murmur intensity</span>
              <span className={`mnv-change-val mnv-${changes.murmur_intensity}`}>{changes.murmur_intensity}</span>
            </div>
          )}
          {changes.measured_delta && (
            <div className="mnv-change-row">
              <span className="mnv-change-key">Measured delta</span>
              <span className="mnv-change-val">{changes.measured_delta}</span>
            </div>
          )}
          {changes.visual_notes && (
            <div className="mnv-change-row">
              <span className="mnv-change-key">Visual</span>
              <span className="mnv-change-val">{changes.visual_notes}</span>
            </div>
          )}
        </div>
      )}

      {updated.length > 0 && (
        <div className="mnv-updated-dx">
          <h4>Updated differential</h4>
          {updated.map((dx, i) => (
            <div key={i} className="mnv-updated-row">
              <span className="mnv-updated-rank">{i + 1}</span>
              <span className="mnv-updated-name">{dx.condition}</span>
              <span className={`rpt-dx-badge ${(dx.likelihood || "").toLowerCase().includes("high") ? "high" : (dx.likelihood || "").toLowerCase().includes("mod") ? "mod" : "low"}`}>
                {dx.likelihood}
              </span>
              {dx.reasoning && <p className="mnv-updated-reasoning">{dx.reasoning}</p>}
            </div>
          ))}
        </div>
      )}

      {comparison?.verdict && (
        <div className="mnv-verdict">
          <strong>Verdict:</strong> {comparison.verdict}
        </div>
      )}
    </motion.div>
  )
}

export default function ManeuverPanel({
  maneuvers,
  sessionId,
  baselineSpectrogramUrl,
  baselineFindings,
  baselineAudioUrl,
  apiBase = "",
}) {
  const fileInputRef = useRef(null)
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [comparison, setComparison] = useState(null)

  if (!maneuvers || maneuvers.length === 0) return null

  const handleSelect = (maneuver) => {
    setSelected(maneuver)
    setError(null)
    fileInputRef.current?.click()
  }

  const handleFile = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ""
    if (!file || !selected || !sessionId) return

    setLoading(true)
    setError(null)
    setComparison(null)

    try {
      const form = new FormData()
      form.append("audio_file", file)
      form.append("session_id", sessionId)
      form.append("maneuver_id", selected.id)

      const resp = await fetch(`${apiBase}/api/maneuver`, { method: "POST", body: form })
      if (!resp.ok) {
        const msg = await resp.text()
        throw new Error(msg || `Server returned ${resp.status}`)
      }
      const data = await resp.json()
      setComparison(data.comparison)
    } catch (err) {
      setError(err.message || "Maneuver comparison failed")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="mnv-panel">
      <div className="mnv-header">
        <Zap size={15} color="var(--accent)" />
        <h2>Agent Action: Recommended Maneuver</h2>
        <span className="mnv-header-sub">The agent has requested a follow-up recording to resolve diagnostic uncertainty</span>
      </div>

      <div className="mnv-cards">
        {maneuvers.map((m, i) => (
          <ManeuverCard
            key={i}
            maneuver={m}
            selected={selected?.id === m.id}
            onSelect={handleSelect}
            disabled={loading}
          />
        ))}
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept="audio/wav,audio/wave,audio/x-wav,audio/mpeg,.wav,.mp3"
        onChange={handleFile}
        style={{ display: "none" }}
      />

      <AnimatePresence>
        {loading && (
          <motion.div
            className="mnv-loading"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <Loader2 size={16} className="mnv-spin" />
            <span>Comparing {selected?.label} recording against baseline...</span>
          </motion.div>
        )}
      </AnimatePresence>

      {error && (
        <div className="mnv-error">
          <AlertCircle size={14} />
          <span>{error}</span>
        </div>
      )}

      {comparison && selected && (
        <ComparisonPanel
          sessionId={sessionId}
          maneuver={selected}
          comparison={comparison}
          baselineSpectrogramUrl={baselineSpectrogramUrl}
          baselineFindings={baselineFindings}
          baselineAudioUrl={baselineAudioUrl}
          apiBase={apiBase}
        />
      )}

      {!loading && !comparison && (
        <div className="mnv-hint">
          <Upload size={12} />
          <span>Click a maneuver card above to upload the post-maneuver recording</span>
        </div>
      )}
    </div>
  )
}
