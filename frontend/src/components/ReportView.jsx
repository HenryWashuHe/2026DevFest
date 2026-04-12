import { useState, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import {
  ArrowLeft, Stethoscope, AlertTriangle, ShieldCheck,
  ClipboardList, MessageCircleQuestion, ChevronRight, ChevronDown,
  Activity, BookOpen, TrendingUp, Download,
} from "lucide-react"
import AnnotatedSpectrogram from "./AnnotatedSpectrogram"
import ManeuverPanel from "./ManeuverPanel"
import SpectrogramLightbox, { ExpandHint } from "./SpectrogramLightbox"
import ClassifierBar from "./ClassifierBar"
import KeyMetrics from "./KeyMetrics"
import AnalystSummary from "./AnalystSummary"
import FollowUpQuestions from "./FollowUpQuestions"
import ThemeToggle from "./ThemeToggle"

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

/* ── Section wrapper with reveal animation ── */
function Section({ children, delay = 0, className = "" }) {
  return (
    <motion.section
      className={`rpt-section ${className}`}
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.35 }}
    >
      {children}
    </motion.section>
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
  const r = 24, circ = 2 * Math.PI * r
  return (
    <div className="rpt-confidence-ring">
      <svg width="58" height="58" viewBox="0 0 58 58">
        <circle cx="29" cy="29" r={r} fill="none" stroke="var(--border)" strokeWidth="3" />
        <motion.circle
          cx="29" cy="29" r={r} fill="none" stroke={c.color} strokeWidth="3"
          strokeLinecap="round" strokeDasharray={circ}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: circ * (1 - c.pct / 100) }}
          transition={{ duration: 1.2, ease: "easeOut" }}
          style={{ transform: "rotate(-90deg)", transformOrigin: "center" }}
        />
        <text x="29" y="33" textAnchor="middle" fontSize="13" fontWeight="700" fill={c.color}>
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
  const [expanded, setExpanded] = useState(index === 0)
  const lClass = (dx.likelihood || "").toLowerCase().includes("high") ? "high"
    : (dx.likelihood || "").toLowerCase().includes("moderate") ? "mod" : "low"
  return (
    <motion.div
      className="rpt-dx-card"
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.07 }}
    >
      <button className="rpt-dx-header" onClick={() => setExpanded(!expanded)} type="button">
        <span className="rpt-dx-rank">{index + 1}</span>
        <div className="rpt-dx-info">
          <div className="rpt-dx-top-row">
            <span className="rpt-dx-name">{dx.condition}</span>
            <span className={`rpt-dx-badge ${lClass}`}>{dx.likelihood}</span>
            {dx.must_not_miss && <span className="rpt-dx-flag">Must not miss</span>}
          </div>
          <LikelihoodBar likelihood={dx.likelihood} />
        </div>
        <motion.div animate={{ rotate: expanded ? 90 : 0 }} transition={{ duration: 0.15 }} style={{ flexShrink: 0 }}>
          <ChevronRight size={14} color="var(--text-muted)" />
        </motion.div>
      </button>
      <AnimatePresence>
        {expanded && dx.reasoning && (
          <motion.div
            className="rpt-dx-reasoning"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <Prose text={dx.reasoning} />
          </motion.div>
        )}
      </AnimatePresence>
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

/* ── Key Metrics wrapper (only renders if metrics exist) ── */
function KeyMetricsSection({ analystFindings }) {
  if (!analystFindings) return null
  return (
    <Section delay={0.1} className="rpt-full-width rpt-metrics-section">
      <div className="rpt-section-header">
        <Activity size={15} color="var(--accent)" />
        <h2>Key Measurements</h2>
      </div>
      <KeyMetrics analystFindings={analystFindings} />
    </Section>
  )
}

/* ════════════════════════════════════════════ */
/* REPORT VIEW — Two-column balanced layout    */
/* ════════════════════════════════════════════ */

export default function ReportView({
  analysis,
  analystFindings,
  classifierResult,
  reviewerFeedback,
  round,
  spectrogramUrl,
  audioUrl,
  patient,
  onFollowUp,
  onBack,
  loading,
  theme,
  onToggleTheme,
}) {
  const [lightboxOpen, setLightboxOpen] = useState(false)

  const handlePrint = useCallback(() => {
    window.print()
  }, [])

  if (!analysis) return null

  const {
    differential_diagnosis = [],
    educational_explanation = "",
    confidence_level = "",
    recommended_next_steps = [],
    red_flags = [],
    clinical_note_soap,
    follow_up_questions = [],
    suggested_maneuvers = [],
  } = analysis

  // Extract session id from spectrogramUrl so ManeuverPanel can post back
  const sessionId = (() => {
    if (!spectrogramUrl) return null
    const m = spectrogramUrl.match(/\/api\/spectrogram\/([^/?]+)/)
    return m ? m[1] : null
  })()

  const biases = reviewerFeedback?.biases_detected || []
  const missed = reviewerFeedback?.missed_conditions || []
  const topDx = differential_diagnosis[0]
  const hasSafetyItems = biases.length > 0 || missed.length > 0

  return (
    <div className="rpt-container">
      {/* ── Topbar ── */}
      <header className="rpt-topbar no-print">
        <button className="av-back-btn" onClick={onBack}>
          <ArrowLeft size={16} />
          <span>Pipeline</span>
        </button>
        <h1 className="av-topbar-title">Diagnostic Report</h1>
        <div className="rpt-topbar-actions">
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
          <button className="rpt-download-btn" onClick={handlePrint} type="button">
            <Download size={14} />
            <span>Download</span>
          </button>
        </div>
      </header>

      {/* ── Print-only header ── */}
      <div className="rpt-print-header print-only">
        <h1>AuscultAI Diagnostic Report</h1>
        <div className="rpt-print-meta">
          {patient && (
            <span>
              Patient: {patient.age ? `${patient.age}y` : ""}
              {patient.sex ? ` ${patient.sex}` : ""}
              {patient.auscultation_location ? ` | ${patient.auscultation_location}` : ""}
            </span>
          )}
          <span>Generated: {new Date().toLocaleDateString()}</span>
        </div>
      </div>

      <div className="rpt-content">
        {/* 1. Hero: Primary Finding + Confidence — full width */}
        <Section delay={0} className="rpt-hero-section rpt-full-width">
          <div className="rpt-hero">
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
          </div>
        </Section>

        {/* 2. Red Flags — full width, always visible */}
        {red_flags.length > 0 && (
          <Section delay={0.06} className="rpt-red-flags-section rpt-full-width">
            <div className="rpt-section-header">
              <AlertTriangle size={15} color="var(--danger)" />
              <h2>Red Flags</h2>
              <span className="rpt-count-badge danger">{red_flags.length}</span>
            </div>
            <div className="rpt-red-flags-grid">
              {red_flags.map((flag, i) => (
                <motion.div
                  key={i}
                  className="rpt-red-flag-item"
                  initial={{ opacity: 0, x: -6 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.06 + i * 0.04 }}
                >
                  <AlertTriangle size={12} className="rpt-red-flag-icon" />
                  <span>{flag}</span>
                </motion.div>
              ))}
            </div>
          </Section>
        )}

        {/* Agentic Action — Maneuver Panel */}
        {suggested_maneuvers.length > 0 && (
          <Section delay={0.08} className="rpt-full-width no-print">
            <ManeuverPanel
              maneuvers={suggested_maneuvers}
              sessionId={sessionId}
              baselineSpectrogramUrl={spectrogramUrl}
              baselineFindings={analystFindings}
              baselineAudioUrl={audioUrl}
            />
          </Section>
        )}

        {/* 3. Key Metrics — full width visual cards */}
        <KeyMetricsSection analystFindings={analystFindings} />

        {/* ══ TWO-COLUMN LAYOUT ══ */}
        <div className="rpt-two-col">
          {/* LEFT: Evidence (spectrogram + classifier) */}
          <div className="rpt-col-left">
            <Section delay={0.14}>
              <div className="rpt-section-header">
                <Activity size={15} color="var(--accent)" />
                <h2>Spectrogram</h2>
              </div>
              {spectrogramUrl ? (
                <div className="rpt-spectrogram-clickable">
                  <AnnotatedSpectrogram
                    spectrogramUrl={spectrogramUrl}
                    findings={analystFindings}
                    audioUrl={audioUrl}
                  />
                  <ExpandHint onClick={() => setLightboxOpen(true)} />
                </div>
              ) : (
                <div className="rpt-empty">No spectrogram available</div>
              )}
            </Section>

            <Section delay={0.18}>
              <div className="rpt-section-header">
                <Activity size={15} color="var(--accent)" />
                <h2>CNN Classifier</h2>
              </div>
              <ClassifierBar classifierResult={classifierResult} />
            </Section>

            {/* Analysis Summary — broken into digestible points */}
            {analystFindings?.summary && (
              <Section delay={0.22}>
                <div className="rpt-section-header">
                  <Stethoscope size={15} color="var(--accent)" />
                  <h2>Analysis Summary</h2>
                </div>
                <AnalystSummary summary={analystFindings.summary} />
              </Section>
            )}
          </div>

          {/* RIGHT: Diagnosis + Actions */}
          <div className="rpt-col-right">
            {/* Differential Diagnosis */}
            {differential_diagnosis.length > 0 && (
              <Section delay={0.14}>
                <div className="rpt-section-header">
                  <Stethoscope size={15} color="var(--accent)" />
                  <h2>Differential Diagnosis</h2>
                </div>
                <div className="rpt-dx-list">
                  {differential_diagnosis.map((dx, i) => (
                    <DiagnosisCard key={i} dx={dx} index={i} />
                  ))}
                </div>
              </Section>
            )}

            {/* Next Steps */}
            {recommended_next_steps.length > 0 && (
              <Section delay={0.20}>
                <div className="rpt-section-header">
                  <TrendingUp size={15} color="var(--accent)" />
                  <h2>Next Steps</h2>
                </div>
                <div className="rpt-steps-list">
                  {recommended_next_steps.map((step, i) => (
                    <div key={i} className="rpt-step-item">
                      <ChevronRight size={12} color="var(--accent)" />
                      <span>{step}</span>
                    </div>
                  ))}
                </div>
              </Section>
            )}

            {/* Safety Check */}
            {hasSafetyItems && (
              <Section delay={0.24} className="rpt-safety-section">
                <div className="rpt-section-header">
                  <ShieldCheck size={15} color="var(--warning)" />
                  <h2>Safety Check</h2>
                </div>
                {biases.length > 0 && (
                  <Collapsible title={`Cognitive Biases (${biases.length})`} icon={ShieldCheck} accent="var(--warning)">
                    <div className="rpt-bias-list">
                      {biases.map((bias, i) => {
                        const b = typeof bias === "string" ? { bias_type: "Bias", description: bias, impact: "medium" } : bias
                        const impactColor = b.impact === "high" ? "var(--danger)" : b.impact === "medium" ? "var(--warning)" : "var(--text-muted)"
                        return (
                          <div key={i} className="rpt-bias-card">
                            <div className="rpt-bias-header">
                              <ShieldCheck size={14} color={impactColor} />
                              <span className="rpt-bias-type">{b.bias_type || "Bias"}</span>
                              <span className="rpt-bias-impact" style={{ color: impactColor }}>{b.impact || "medium"}</span>
                            </div>
                            <p className="rpt-bias-desc">{b.description || String(bias)}</p>
                          </div>
                        )
                      })}
                    </div>
                  </Collapsible>
                )}
                {missed.length > 0 && (
                  <Collapsible title={`Missed Conditions (${missed.length})`} icon={AlertTriangle} accent="var(--danger)">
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
              </Section>
            )}
          </div>
        </div>

        {/* ══ FULL WIDTH BOTTOM SECTIONS ══ */}

        {/* Clinical Note (SOAP) — collapsible now */}
        {clinical_note_soap && (
          <Section delay={0.28} className="rpt-full-width">
            <Collapsible title="Clinical Note (SOAP)" icon={ClipboardList} accent="var(--accent)">
              <SoapSection soap={clinical_note_soap} />
            </Collapsible>
          </Section>
        )}

        {/* Learn More — collapsible */}
        {educational_explanation && (
          <Section delay={0.32} className="rpt-full-width">
            <Collapsible title="Learn More" icon={BookOpen} accent="var(--accent)">
              <Prose text={educational_explanation} />
            </Collapsible>
          </Section>
        )}

        {/* Follow-Up Questions */}
        {follow_up_questions.length > 0 && (
          <Section delay={0.36} className="no-print rpt-full-width">
            <div className="rpt-section-header">
              <MessageCircleQuestion size={15} color="var(--accent)" />
              <h2>Follow-Up Questions</h2>
            </div>
            <FollowUpQuestions questions={follow_up_questions} onSubmit={onFollowUp} loading={loading} />
          </Section>
        )}
      </div>

      <p className="av-disclaimer no-print">
        Educational/screening tool only. Always consult a healthcare professional.
      </p>

      {/* Lightbox for expanded spectrogram */}
      <SpectrogramLightbox
        isOpen={lightboxOpen}
        onClose={() => setLightboxOpen(false)}
        spectrogramUrl={spectrogramUrl}
        findings={analystFindings}
      />
    </div>
  )
}
