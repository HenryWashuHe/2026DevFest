import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import {
  ArrowLeft, Stethoscope, AlertTriangle, ShieldCheck,
  ClipboardList, MessageCircleQuestion, ChevronRight,
  Activity, BookOpen, TrendingUp, Microscope, FileText,
} from "lucide-react"
import AnnotatedSpectrogram from "./AnnotatedSpectrogram"
import ClassifierBar from "./ClassifierBar"
import FollowUpQuestions from "./FollowUpQuestions"

/* ── HTML escaping to prevent XSS from Gemini responses ── */
function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;")
}

/* ── Tiny markdown renderer ── */
function Prose({ text }) {
  if (!text) return null
  const lines = String(text).split("\n")
  return (
    <div className="rpt-prose">
      {lines.map((line, i) => {
        const trimmed = line.trim()
        if (!trimmed) return <br key={i} />
        const isBullet = /^[-*]\s/.test(trimmed)
        const safe = escapeHtml(trimmed.replace(/^[-*]\s/, ""))
        const rendered = safe
          .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
          .replace(/\*(.+?)\*/g, "<em>$1</em>")
          .replace(/`(.+?)`/g, '<code>$1</code>')
        if (isBullet) {
          return <div key={i} className="rpt-prose-bullet" dangerouslySetInnerHTML={{ __html: rendered }} />
        }
        return <p key={i} dangerouslySetInnerHTML={{ __html: rendered }} />
      })}
    </div>
  )
}

/* ── Collapsible ── */
function Collapsible({ title, icon: Icon, children, defaultOpen = false, accent }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className={`rpt-collapsible ${open ? "open" : ""}`}>
      <button className="rpt-collapsible-trigger" onClick={() => setOpen(!open)}>
        <div className="rpt-collapsible-left">
          {Icon && <Icon size={15} style={{ color: accent || "var(--text-muted)" }} />}
          <span>{title}</span>
        </div>
        <motion.div animate={{ rotate: open ? 90 : 0 }} transition={{ duration: 0.2 }}>
          <ChevronRight size={14} color="var(--text-muted)" />
        </motion.div>
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            className="rpt-collapsible-body"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
          >
            {children}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

/* ── Confidence ring ── */
function ConfidenceRing({ level }) {
  const cfg = {
    high: { color: "#5a9a6e", pct: 90, label: "High" },
    moderate: { color: "#c4993c", pct: 60, label: "Moderate" },
    low: { color: "#c45050", pct: 30, label: "Low" },
  }
  const c = cfg[(level || "low").toLowerCase()] || cfg.low
  const r = 28, circ = 2 * Math.PI * r
  return (
    <div className="rpt-confidence-ring">
      <svg width="68" height="68" viewBox="0 0 68 68">
        <circle cx="34" cy="34" r={r} fill="none" stroke="var(--border)" strokeWidth="3.5" />
        <motion.circle
          cx="34" cy="34" r={r} fill="none" stroke={c.color} strokeWidth="3.5"
          strokeLinecap="round" strokeDasharray={circ}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: circ * (1 - c.pct / 100) }}
          transition={{ duration: 1.2, ease: "easeOut" }}
          style={{ transform: "rotate(-90deg)", transformOrigin: "center" }}
        />
        <text x="34" y="38" textAnchor="middle" fontSize="14" fontWeight="700" fill={c.color}>
          {c.pct}
        </text>
      </svg>
      <div className="rpt-confidence-meta">
        <span className="rpt-confidence-label" style={{ color: c.color }}>{c.label}</span>
        <span className="rpt-confidence-sub">Confidence</span>
      </div>
    </div>
  )
}

/* ── Likelihood bar ── */
function LikelihoodBar({ likelihood }) {
  const lk = (likelihood || "").toLowerCase()
  const cfg = lk.includes("high") ? { pct: 85, color: "var(--danger)" }
    : lk.includes("moderate") || lk.includes("mod") ? { pct: 55, color: "var(--warning)" }
    : { pct: 25, color: "var(--text-muted)" }
  return (
    <div className="rpt-likelihood-bar">
      <motion.div
        className="rpt-likelihood-fill"
        style={{ background: cfg.color }}
        initial={{ width: 0 }}
        animate={{ width: `${cfg.pct}%` }}
        transition={{ duration: 0.8, ease: "easeOut" }}
      />
    </div>
  )
}

/* ── Diagnosis card ── */
function DiagnosisCard({ dx, index }) {
  const lClass = (dx.likelihood || "").toLowerCase().includes("high") ? "high"
    : (dx.likelihood || "").toLowerCase().includes("moderate") ? "mod" : "low"
  return (
    <motion.div
      className="rpt-dx-card"
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.07 }}
    >
      <div className="rpt-dx-header">
        <span className="rpt-dx-rank">{index + 1}</span>
        <div className="rpt-dx-info">
          <div className="rpt-dx-top-row">
            <span className="rpt-dx-name">{dx.condition}</span>
            <span className={`rpt-dx-badge ${lClass}`}>{dx.likelihood}</span>
            {dx.must_not_miss && <span className="rpt-dx-flag">Must not miss</span>}
          </div>
          <LikelihoodBar likelihood={dx.likelihood} />
        </div>
      </div>
      <Collapsible title="Reasoning" icon={BookOpen} accent="var(--accent)">
        <Prose text={dx.reasoning} />
      </Collapsible>
    </motion.div>
  )
}

/* ── Bias card ── */
function BiasCard({ bias, index }) {
  const b = typeof bias === "string" ? { bias_type: "Bias", description: bias, impact: "medium" } : bias
  const impactColor = b.impact === "high" ? "var(--danger)" : b.impact === "medium" ? "var(--warning)" : "var(--text-muted)"
  return (
    <motion.div
      className="rpt-bias-card"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06 }}
    >
      <div className="rpt-bias-header">
        <ShieldCheck size={14} color={impactColor} />
        <span className="rpt-bias-type">{b.bias_type || "Bias"}</span>
        <span className="rpt-bias-impact" style={{ color: impactColor }}>{b.impact || "medium"}</span>
      </div>
      <p className="rpt-bias-desc">{b.description || String(bias)}</p>
    </motion.div>
  )
}

/* ── SOAP ── */
function SoapSection({ soap }) {
  if (!soap) return null
  const parts = ["subjective", "objective", "assessment", "plan"]
  const labels = { subjective: "S", objective: "O", assessment: "A", plan: "P" }
  return (
    <div className="rpt-soap">
      {parts.map(key => {
        if (!soap[key]) return null
        return (
          <div key={key} className="rpt-soap-row">
            <span className="rpt-soap-letter">{labels[key]}</span>
            <Prose text={soap[key]} />
          </div>
        )
      })}
    </div>
  )
}

/* ════════════════════════════════════════════ */
/* REPORT VIEW                                 */
/* ════════════════════════════════════════════ */

export default function ReportView({
  analysis,
  analystFindings,
  classifierResult,
  reviewerFeedback,
  round,
  spectrogramUrl,
  patient,
  onFollowUp,
  onBack,
  loading,
}) {
  if (!analysis) return null

  const {
    differential_diagnosis = [],
    educational_explanation = "",
    confidence_level = "",
    recommended_next_steps = [],
    red_flags = [],
    clinical_note_soap,
    review_notes = "",
    follow_up_questions = [],
  } = analysis

  const biases = reviewerFeedback?.biases_detected || []
  const missed = reviewerFeedback?.missed_conditions || []
  const topDx = differential_diagnosis[0]

  return (
    <div className="rpt-container">
      {/* ── Topbar ── */}
      <header className="rpt-topbar">
        <button className="av-back-btn" onClick={onBack}>
          <ArrowLeft size={16} />
          <span>Pipeline</span>
        </button>
        <h1 className="av-topbar-title">Diagnostic Report</h1>
        <div style={{ width: 72 }} />
      </header>

      {/* ── Hero: full-width, the "at a glance" ── */}
      <motion.section
        className="rpt-hero"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <ConfidenceRing level={confidence_level} />
        <div className="rpt-hero-divider" />
        <div className="rpt-hero-main">
          {topDx && (
            <>
              <span className="rpt-hero-label">Primary Finding</span>
              <span className="rpt-hero-condition">{topDx.condition}</span>
              <div className="rpt-hero-badges">
                <span className={`rpt-dx-badge ${(topDx.likelihood || "").toLowerCase().includes("high") ? "high" : "mod"}`}>
                  {topDx.likelihood}
                </span>
                {topDx.must_not_miss && <span className="rpt-dx-flag">Must not miss</span>}
              </div>
            </>
          )}
        </div>
        {/* Quick stats */}
        <div className="rpt-hero-stats">
          <div className="rpt-hero-stat">
            <span className="rpt-hero-stat-value">{differential_diagnosis.length}</span>
            <span className="rpt-hero-stat-label">Diagnoses</span>
          </div>
          <div className="rpt-hero-stat">
            <span className="rpt-hero-stat-value">{biases.length}</span>
            <span className="rpt-hero-stat-label">Biases Found</span>
          </div>
          <div className="rpt-hero-stat">
            <span className="rpt-hero-stat-value">Round {round || 1}</span>
            <span className="rpt-hero-stat-label">Analysis</span>
          </div>
        </div>
      </motion.section>

      {/* ── Red flags ── */}
      {red_flags.length > 0 && (
        <motion.div
          className="rpt-red-flags-section"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
        >
          <Collapsible
            title={`Red Flags (${red_flags.length})`}
            icon={AlertTriangle}
            accent="var(--danger)"
            defaultOpen={red_flags.length <= 3}
          >
            <div className="rpt-red-flags-list">
              {red_flags.map((flag, i) => (
                <motion.div
                  key={i}
                  className="rpt-red-flag-item"
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.04 }}
                >
                  <AlertTriangle size={12} className="rpt-red-flag-icon" />
                  <span>{flag}</span>
                </motion.div>
              ))}
            </div>
          </Collapsible>
        </motion.div>
      )}

      {/* ── Two-column body ── */}
      <div className="rpt-body">
        {/* LEFT: Clinical story */}
        <div className="rpt-col-main">
          {/* Spectrogram */}
          <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <div className="rpt-card-header">
              <Activity size={15} color="var(--accent)" />
              <h2>Spectrogram Analysis</h2>
            </div>
            {spectrogramUrl ? (
              <AnnotatedSpectrogram spectrogramUrl={spectrogramUrl} findings={analystFindings} />
            ) : (
              <div className="rpt-empty">No spectrogram available</div>
            )}
          </motion.div>

          {/* Differential */}
          <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
            <div className="rpt-card-header">
              <Stethoscope size={15} color="var(--accent)" />
              <h2>Differential Diagnosis</h2>
            </div>
            <div className="rpt-dx-list">
              {differential_diagnosis.map((dx, i) => (
                <DiagnosisCard key={i} dx={dx} index={i} />
              ))}
            </div>
          </motion.div>

          {/* Educational */}
          {educational_explanation && (
            <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }}>
              <div className="rpt-card-header">
                <BookOpen size={15} color="var(--accent)" />
                <h2>What This Means</h2>
              </div>
              <Prose text={educational_explanation} />
            </motion.div>
          )}
        </div>

        {/* RIGHT: Evidence & actions */}
        <div className="rpt-col-side">
          {/* CNN Classifier */}
          <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.12 }}>
            <div className="rpt-card-header">
              <Microscope size={15} color="var(--accent)" />
              <h2>CNN Evidence</h2>
            </div>
            <ClassifierBar classifierResult={classifierResult} />
          </motion.div>

          {/* Biases */}
          {biases.length > 0 && (
            <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.18 }}>
              <Collapsible title={`Cognitive Biases (${biases.length})`} icon={ShieldCheck} accent="var(--warning)" defaultOpen>
                <div className="rpt-bias-list">
                  {biases.map((b, i) => <BiasCard key={i} bias={b} index={i} />)}
                </div>
              </Collapsible>
              {missed.length > 0 && (
                <Collapsible title={`Potentially Missed (${missed.length})`} icon={AlertTriangle} accent="var(--danger)">
                  <div className="rpt-missed-list">
                    {missed.map((c, i) => (
                      <div key={i} className="rpt-missed-item">
                        <span className="rpt-missed-name">{typeof c === "string" ? c : c.condition}</span>
                        {c.why_consider && <span className="rpt-missed-why">{c.why_consider}</span>}
                      </div>
                    ))}
                  </div>
                </Collapsible>
              )}
            </motion.div>
          )}

          {/* Next Steps */}
          {recommended_next_steps.length > 0 && (
            <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.22 }}>
              <div className="rpt-card-header">
                <TrendingUp size={15} color="var(--accent)" />
                <h2>Next Steps</h2>
              </div>
              <div className="rpt-steps-list">
                {recommended_next_steps.map((step, i) => (
                  <div key={i} className="rpt-step-item">
                    <TrendingUp size={12} color="var(--accent)" />
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            </motion.div>
          )}

          {/* SOAP Note */}
          {clinical_note_soap && (
            <motion.div className="rpt-card" initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.28 }}>
              <Collapsible title="SOAP Clinical Note" icon={ClipboardList} accent="var(--accent)">
                <SoapSection soap={clinical_note_soap} />
              </Collapsible>
            </motion.div>
          )}
        </div>
      </div>

      {/* ── Follow-up: full width at bottom ── */}
      {follow_up_questions.length > 0 && (
        <motion.div
          className="rpt-followup-section"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.35 }}
        >
          <div className="rpt-card">
            <div className="rpt-card-header">
              <MessageCircleQuestion size={15} color="var(--accent)" />
              <h2>Follow-Up Questions</h2>
            </div>
            <FollowUpQuestions questions={follow_up_questions} onSubmit={onFollowUp} loading={loading} />
          </div>
        </motion.div>
      )}

      <p className="av-disclaimer">
        Educational/screening tool only. Always consult a healthcare professional.
      </p>
    </div>
  )
}
