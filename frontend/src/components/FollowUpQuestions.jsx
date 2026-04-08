import { useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { MessageCircleQuestion } from "lucide-react"

export default function FollowUpQuestions({ questions, onSubmit, loading }) {
  const [answers, setAnswers] = useState({})

  if (!questions || questions.length === 0) return null

  const updateAnswer = (question, value) => {
    setAnswers({ ...answers, [question]: value })
  }

  const handleSubmit = () => {
    const filled = Object.entries(answers).filter(([, v]) => v.trim())
    if (filled.length === 0) return
    onSubmit(Object.fromEntries(filled))
    setAnswers({})
  }

  const hasAnswers = Object.values(answers).some((v) => v.trim())

  // Handle both string questions and object questions (with rationale)
  const normalizeQuestion = (q) => {
    if (typeof q === "string") return { text: q, rationale: null, discriminates: null }
    return {
      text: q.question || q.text || String(q),
      rationale: q.rationale || null,
      discriminates: q.discriminates_between || null,
    }
  }

  return (
    <div className="followup-section">
      <div style={{
        display: "flex",
        alignItems: "center",
        gap: 8,
        marginBottom: 12,
      }}>
        <MessageCircleQuestion size={16} color="var(--accent)" />
        <h3 style={{
          color: "var(--accent)",
          fontSize: "0.85rem",
          fontWeight: 600,
          margin: 0,
        }}>
          Follow-Up Questions
        </h3>
      </div>

      <AnimatePresence>
        {questions.map((q, i) => {
          const { text, rationale, discriminates } = normalizeQuestion(q)
          const key = typeof q === "string" ? q : text

          return (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.08 }}
              className="followup-question"
            >
              <p>{text}</p>
              {rationale && (
                <div style={{
                  fontSize: "0.75rem",
                  color: "var(--text-muted)",
                  marginBottom: 6,
                  fontStyle: "italic",
                }}>
                  {rationale}
                </div>
              )}
              {discriminates && (
                <div style={{
                  display: "flex",
                  gap: 4,
                  marginBottom: 6,
                  flexWrap: "wrap",
                }}>
                  {(Array.isArray(discriminates) ? discriminates : [discriminates]).map((d, j) => (
                    <span key={j} className="evidence-tag" style={{ fontSize: "0.6rem" }}>
                      {d}
                    </span>
                  ))}
                </div>
              )}
              <div style={{ display: "flex", gap: 4, marginBottom: 6 }}>
                {["Yes", "No", "Unsure"].map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    onClick={() => updateAnswer(key, chip)}
                    style={{
                      padding: "4px 10px",
                      fontSize: "0.7rem",
                      fontWeight: 500,
                      fontFamily: "inherit",
                      borderRadius: 12,
                      border: "1px solid var(--border)",
                      background: answers[key] === chip ? "var(--accent)" : "var(--bg-card)",
                      color: answers[key] === chip ? "white" : "var(--text-secondary)",
                      cursor: "pointer",
                      transition: "all 0.15s ease",
                    }}
                  >
                    {chip}
                  </button>
                ))}
              </div>
              <input
                type="text"
                placeholder="Or type a detailed answer..."
                value={answers[key] || ""}
                onChange={(e) => updateAnswer(key, e.target.value)}
              />
            </motion.div>
          )
        })}
      </AnimatePresence>

      <button
        className="btn-primary"
        onClick={handleSubmit}
        disabled={!hasAnswers || loading}
      >
        {loading ? "Analyzing..." : "Submit Answers & Refine Diagnosis"}
      </button>
    </div>
  )
}
