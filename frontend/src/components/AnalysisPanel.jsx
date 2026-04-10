import { motion, AnimatePresence } from "framer-motion"
import * as Tabs from "@radix-ui/react-tabs"
import { AlertTriangle, BookOpen, ClipboardList, FileText, Activity } from "lucide-react"
import ClassifierBar from "./ClassifierBar"
import ConfidenceMeter from "./ConfidenceMeter"

function getLikelihoodClass(likelihood) {
  const l = (likelihood || "").toLowerCase()
  if (l.includes("high")) return "likelihood-high"
  if (l.includes("moderate") || l.includes("medium")) return "likelihood-moderate"
  return "likelihood-low"
}

function RedFlagsBanner({ flags }) {
  if (!flags || flags.length === 0) return null

  return (
    <motion.div
      initial={{ opacity: 0, y: -4 }}
      animate={{ opacity: 1, y: 0 }}
      style={{
        background: "var(--danger-light)",
        border: "1px solid var(--danger)",
        borderRadius: 6,
        padding: "10px 14px",
        marginBottom: 16,
        fontSize: "0.85rem",
        color: "var(--danger)",
        display: "flex",
        alignItems: "flex-start",
        gap: 8,
      }}
    >
      <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
      <div>
        <strong>Red Flags: </strong>
        {flags.join(" | ")}
      </div>
    </motion.div>
  )
}

function DiagnosisCard({ dx, index }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: -8 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: index * 0.08 }}
      className="diagnosis-card"
    >
      <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 6 }}>
        <span className="condition">
          {index + 1}. {dx.condition}
        </span>
        <span className={`likelihood ${getLikelihoodClass(dx.likelihood)}`}>
          {dx.likelihood}
        </span>
        {dx.must_not_miss && (
          <span style={{
            fontSize: "0.65rem",
            fontWeight: 700,
            padding: "2px 6px",
            borderRadius: 4,
            background: "var(--danger-light)",
            color: "var(--danger)",
            textTransform: "uppercase",
          }}>
            Must not miss
          </span>
        )}
      </div>
      <p className="reasoning">{dx.reasoning}</p>
      {(dx.supporting_evidence || dx.supporting_measurements) && (
        <div style={{ marginTop: 6, display: "flex", flexWrap: "wrap", gap: 4 }}>
          {(Array.isArray(dx.supporting_evidence || dx.supporting_measurements) ? (dx.supporting_evidence || dx.supporting_measurements) : [dx.supporting_evidence || dx.supporting_measurements]).map((ev, i) => (
            <span key={i} className="evidence-tag">{ev}</span>
          ))}
        </div>
      )}
    </motion.div>
  )
}

function SoapNote({ soap }) {
  if (!soap) return null

  const sections = ["subjective", "objective", "assessment", "plan"]

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
      {sections.map((key) => {
        if (!soap[key]) return null
        return (
          <motion.div
            key={key}
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            style={{
              background: "var(--bg-input)",
              borderRadius: 6,
              padding: "12px 16px",
              borderLeft: "3px solid var(--accent)",
            }}
          >
            <div style={{
              fontSize: "0.7rem",
              fontWeight: 700,
              color: "var(--accent)",
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              marginBottom: 4,
            }}>
              {key}
            </div>
            <div style={{
              fontSize: "0.85rem",
              color: "var(--text-secondary)",
              lineHeight: 1.6,
            }}>
              {soap[key]}
            </div>
          </motion.div>
        )
      })}
    </div>
  )
}

function ReviewerNotes({ notes, reviewerFeedback }) {
  const hasNotes = notes && notes.length > 0
  const hasFeedback = reviewerFeedback && Object.keys(reviewerFeedback).length > 0

  if (!hasNotes && !hasFeedback) return null

  const biases = reviewerFeedback?.biases_detected || []
  const missed = reviewerFeedback?.missed_conditions || []
  const quality = reviewerFeedback?.overall_quality

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      {hasNotes && (
        <div className="education-text" style={{ borderLeft: "3px solid var(--warning)", paddingLeft: 14 }}>
          {notes}
        </div>
      )}
      {biases.length > 0 && (
        <div>
          <div style={{
            fontSize: "0.75rem",
            fontWeight: 600,
            color: "var(--warning)",
            marginBottom: 6,
          }}>
            Cognitive Biases Detected
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {biases.map((bias, i) => (
              <div key={i} style={{
                fontSize: "0.8rem",
                color: "var(--text-secondary)",
                padding: "6px 10px",
                background: "var(--warning-light)",
                borderRadius: 4,
              }}>
                {typeof bias === "string" ? bias : bias.bias || JSON.stringify(bias)}
              </div>
            ))}
          </div>
        </div>
      )}
      {missed.length > 0 && (
        <div>
          <div style={{
            fontSize: "0.75rem",
            fontWeight: 600,
            color: "var(--danger)",
            marginBottom: 6,
          }}>
            Potentially Missed Conditions
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {missed.map((cond, i) => (
              <span key={i} className="evidence-tag" style={{
                background: "var(--danger-light)",
                color: "var(--danger)",
              }}>
                {typeof cond === "string" ? cond : cond.condition || JSON.stringify(cond)}
              </span>
            ))}
          </div>
        </div>
      )}
      {quality && (
        <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>
          Overall quality assessment: <strong>{quality}</strong>
        </div>
      )}
    </div>
  )
}

export default function AnalysisPanel({
  analysis,
  round,
  classifierResult,
  reviewerFeedback,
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
  } = analysis

  const tabItems = [
    { value: "diagnosis", label: "Diagnosis", Icon: Activity },
    { value: "evidence", label: "Evidence", Icon: BookOpen },
    { value: "soap", label: "SOAP Note", Icon: ClipboardList },
    { value: "raw", label: "Raw Data", Icon: FileText },
  ]

  return (
    <div className="card analysis-panel fade-in">
      {/* Header with confidence meter */}
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>ANALYSIS RESULTS</h2>
      </div>

      <ConfidenceMeter level={confidence_level} round={round} />
      <RedFlagsBanner flags={red_flags} />

      <Tabs.Root defaultValue="diagnosis">
        <Tabs.List
          style={{
            display: "flex",
            gap: 0,
            borderBottom: "1px solid var(--border)",
            marginBottom: 20,
          }}
        >
          {tabItems.map(({ value, label, Icon }) => (
            <Tabs.Trigger
              key={value}
              value={value}
              style={{
                flex: 1,
                padding: "10px 0",
                background: "none",
                border: "none",
                borderBottom: "2px solid transparent",
                cursor: "pointer",
                fontSize: "0.78rem",
                fontWeight: 600,
                fontFamily: "inherit",
                color: "var(--text-muted)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: 6,
                transition: "color 0.2s, border-color 0.2s",
              }}
              className="tab-trigger"
            >
              <Icon size={14} />
              {label}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        {/* DIAGNOSIS TAB */}
        <Tabs.Content value="diagnosis">
          <AnimatePresence mode="wait">
            <motion.div
              key="diagnosis"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
            >
              {differential_diagnosis.map((dx, i) => (
                <DiagnosisCard key={i} dx={dx} index={i} />
              ))}

              {educational_explanation && (
                <div style={{ marginTop: 16 }}>
                  <div style={{
                    fontSize: "0.75rem",
                    fontWeight: 600,
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.05em",
                    marginBottom: 8,
                  }}>
                    Educational Explanation
                  </div>
                  <div className="education-text">{educational_explanation}</div>
                </div>
              )}

              {recommended_next_steps.length > 0 && (
                <div style={{ marginTop: 16 }}>
                  <div style={{
                    fontSize: "0.75rem",
                    fontWeight: 600,
                    color: "var(--text-muted)",
                    textTransform: "uppercase",
                    letterSpacing: "0.05em",
                    marginBottom: 8,
                  }}>
                    Recommended Next Steps
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                    {recommended_next_steps.map((step, i) => (
                      <div key={i} style={{
                        fontSize: "0.85rem",
                        color: "var(--text-secondary)",
                        padding: "8px 12px",
                        background: "var(--bg-input)",
                        borderRadius: 4,
                        display: "flex",
                        alignItems: "center",
                        gap: 8,
                      }}>
                        <span style={{
                          width: 20,
                          height: 20,
                          borderRadius: "50%",
                          background: "var(--accent-light)",
                          color: "var(--accent)",
                          fontSize: "0.65rem",
                          fontWeight: 700,
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "center",
                          flexShrink: 0,
                        }}>
                          {i + 1}
                        </span>
                        {step}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </Tabs.Content>

        {/* EVIDENCE TAB */}
        <Tabs.Content value="evidence">
          <AnimatePresence mode="wait">
            <motion.div
              key="evidence"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
            >
              <ClassifierBar classifierResult={classifierResult} />
              <ReviewerNotes notes={review_notes} reviewerFeedback={reviewerFeedback} />
            </motion.div>
          </AnimatePresence>
        </Tabs.Content>

        {/* SOAP NOTE TAB */}
        <Tabs.Content value="soap">
          <AnimatePresence mode="wait">
            <motion.div
              key="soap"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
            >
              {clinical_note_soap ? (
                <SoapNote soap={clinical_note_soap} />
              ) : (
                <div style={{
                  padding: 24,
                  textAlign: "center",
                  color: "var(--text-muted)",
                  fontSize: "0.85rem",
                }}>
                  SOAP note not available for this analysis.
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </Tabs.Content>

        {/* RAW DATA TAB */}
        <Tabs.Content value="raw">
          <AnimatePresence mode="wait">
            <motion.div
              key="raw"
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
            >
              <pre style={{
                background: "var(--bg-input)",
                borderRadius: 6,
                padding: 16,
                fontSize: "0.7rem",
                color: "var(--text-secondary)",
                overflow: "auto",
                maxHeight: 400,
                lineHeight: 1.5,
                fontFamily: "'SF Mono', 'Fira Code', monospace",
              }}>
                {JSON.stringify(analysis, null, 2)}
              </pre>
            </motion.div>
          </AnimatePresence>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  )
}
