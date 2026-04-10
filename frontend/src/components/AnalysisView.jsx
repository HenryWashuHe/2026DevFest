import { motion } from "framer-motion"
import { ArrowLeft, FileText } from "lucide-react"
import PipelineVisualizer from "./PipelineVisualizer"
import ThemeToggle from "./ThemeToggle"

export default function AnalysisView({
  pipelineEvents,
  currentAgent,
  analysis,
  loading,
  error,
  onBack,
  onViewReport,
  theme,
  onToggleTheme,
}) {
  return (
    <div className="av-container">
      <motion.header
        className="av-topbar"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <button className="av-back-btn" onClick={onBack}>
          <ArrowLeft size={16} />
          <span>Back</span>
        </button>
        <h1 className="av-topbar-title">AuscultAI</h1>
        <div className="av-topbar-right" style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <ThemeToggle theme={theme} onToggle={onToggleTheme} />
          {loading && (
            <motion.span
              className="av-topbar-status"
              animate={{ opacity: [1, 0.4, 1] }}
              transition={{ duration: 1.2, repeat: Infinity }}
            >
              Analyzing...
            </motion.span>
          )}
          {!loading && analysis && (
            <span className="av-topbar-status done">Complete</span>
          )}
        </div>
      </motion.header>

      {error && (
        <motion.div className="av-error" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
          {error}
        </motion.div>
      )}

      {/* Pipeline fills the remaining viewport */}
      <div className="av-pipeline-full">
        <PipelineVisualizer events={pipelineEvents} currentAgent={currentAgent} />
      </div>

      {/* Floating View Report CTA */}
      {analysis && !loading && (
        <motion.div
          className="av-report-float"
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, type: "spring", stiffness: 200 }}
        >
          <button className="av-report-btn" onClick={onViewReport}>
            <FileText size={18} />
            <div>
              <span className="av-report-btn-title">View Diagnostic Report</span>
              <span className="av-report-btn-sub">
                {(analysis.differential_diagnosis || []).length} findings ready
              </span>
            </div>
          </button>
        </motion.div>
      )}
    </div>
  )
}
