import { useCallback, useMemo, useState } from "react"
import { motion, AnimatePresence } from "framer-motion"
import "./App.css"
import PatientForm from "./components/PatientForm"
import AudioUpload from "./components/AudioUpload"
import AuscultationLocationPicker from "./components/AuscultationLocationPicker"
import AnalysisView from "./components/AnalysisView"
import ReportView from "./components/ReportView"
import ThemeToggle from "./components/ThemeToggle"
import useAppState from "./hooks/useAppState"
import useSSEStream from "./hooks/useSSEStream"
import useTheme from "./hooks/useTheme"

const API_BASE = ""

function App() {
  const { theme, toggleTheme } = useTheme()
  const { state, dispatch, setPatient, setAudioFile, setError } = useAppState()
  const {
    patient, audioFile, loading, error, sessionId,
    analysis, analystFindings, classifierResult, reviewerFeedback,
    round, pipelineEvents, currentAgent, view,
  } = state

  const sseCallbacks = useMemo(() => ({
    onInit: (id) => dispatch({ type: "SET_SESSION_ID", payload: id }),
    onAgentStarted: (agent) => dispatch({ type: "AGENT_STARTED", payload: agent }),
    onEvent: (event) => dispatch({ type: "PIPELINE_EVENT", payload: event }),
    onComplete: (data) => dispatch({ type: "ANALYSIS_COMPLETE", payload: data }),
    onError: (msg) => dispatch({ type: "SET_ERROR", payload: msg }),
  }), [dispatch])

  const { startStream } = useSSEStream(sseCallbacks)

  const [recording, setRecording] = useState(false)
  const [recordingSecondsLeft, setRecordingSecondsLeft] = useState(15)

  const handleRecord = useCallback(async () => {
    if (patient.age === "" || patient.age === null || patient.age === undefined) {
      setError("Please enter the patient's age before recording.")
      return
    }

    setRecording(true)
    setRecordingSecondsLeft(15)

    const countdown = setInterval(() => {
      setRecordingSecondsLeft((s) => {
        if (s <= 1) { clearInterval(countdown); return 0 }
        return s - 1
      })
    }, 1000)

    dispatch({ type: "START_ANALYSIS" })
    window.scrollTo({ top: 0 })

    const formData = new FormData()
    formData.append("age", String(parseInt(patient.age, 10) || 0))
    formData.append("sex", patient.sex || "unknown")
    formData.append("symptoms", patient.symptoms)
    formData.append("medical_history", patient.medical_history)
    formData.append("auscultation_location", patient.auscultation_location)
    formData.append("duration", "15")

    await startStream(`${API_BASE}/api/record/stream`, {
      method: "POST",
      body: formData,
    })

    clearInterval(countdown)
    setRecording(false)
  }, [patient, dispatch, setError, startStream])

  const handleAnalyze = useCallback(async () => {
    if (!audioFile) return
    if (patient.age === "" || patient.age === null || patient.age === undefined) {
      setError("Please enter the patient's age before analyzing.")
      return
    }

    dispatch({ type: "START_ANALYSIS" })
    window.scrollTo({ top: 0 })

    const formData = new FormData()
    formData.append("audio_file", audioFile)
    formData.append("age", String(parseInt(patient.age, 10) || 0))
    formData.append("sex", patient.sex || "unknown")
    formData.append("symptoms", patient.symptoms)
    formData.append("medical_history", patient.medical_history)
    formData.append("auscultation_location", patient.auscultation_location)

    await startStream(`${API_BASE}/api/analyze/stream`, {
      method: "POST",
      body: formData,
    })
  }, [audioFile, patient, dispatch, setError, startStream])

  const handleFollowUp = useCallback(async (answers) => {
    if (!sessionId) return

    dispatch({ type: "START_ANALYSIS" })
    window.scrollTo({ top: 0 })

    await startStream(`${API_BASE}/api/followup/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, answers }),
    })
  }, [sessionId, dispatch, startStream])

  const handleBack = useCallback(() => {
    dispatch({ type: "RESET" })
    window.scrollTo({ top: 0 })
  }, [dispatch])

  const spectrogramUrl = useMemo(
    () => sessionId ? `${API_BASE}/api/spectrogram/${sessionId}?t=${Date.now()}` : null,
    [sessionId]
  )

  const audioUrl = useMemo(
    () => sessionId ? `${API_BASE}/api/audio/${sessionId}` : null,
    [sessionId]
  )

  const handleViewReport = useCallback(() => {
    dispatch({ type: "SET_VIEW", payload: "report" })
    window.scrollTo({ top: 0 })
  }, [dispatch])

  const handleBackToPipeline = useCallback(() => {
    dispatch({ type: "SET_VIEW", payload: "analysis" })
    window.scrollTo({ top: 0 })
  }, [dispatch])

  return (
    <AnimatePresence mode="wait">
      {view === "input" && (
        <motion.div
          key="input"
          className="app"
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -40 }}
          transition={{ duration: 0.3, ease: "easeInOut" }}
        >
          <header className="app-header">
            <div>
              <h1>AuscultAI</h1>
              <p>Multimodal auscultation decision support — built for point-of-care clinicians and medical trainees</p>
            </div>
            <ThemeToggle theme={theme} onToggle={toggleTheme} />
          </header>

          {error && (
            <div className="input-error-banner">
              <span style={{ fontWeight: 700 }}>!</span>
              {error}
            </div>
          )}

          <div className="guided-flow">
            <section className="guided-step">
              <div className="guided-step-header">
                <span className="guided-step-num">1</span>
                <div>
                  <h2 className="guided-step-title">Patient Context</h2>
                  <p className="guided-step-desc">Demographics and clinical history</p>
                </div>
              </div>
              <PatientForm patient={patient} onChange={setPatient} />
            </section>

            <section className="guided-step">
              <div className="guided-step-header">
                <span className="guided-step-num">2</span>
                <div>
                  <h2 className="guided-step-title">Recording Location</h2>
                  <p className="guided-step-desc">Where the stethoscope was placed</p>
                </div>
              </div>
              <AuscultationLocationPicker
                value={patient.auscultation_location}
                onChange={(loc) => setPatient({ ...patient, auscultation_location: loc })}
              />
            </section>

            <section className="guided-step">
              <div className="guided-step-header">
                <span className="guided-step-num">3</span>
                <div>
                  <h2 className="guided-step-title">Audio Recording</h2>
                  <p className="guided-step-desc">Upload a heart or lung sound recording</p>
                </div>
              </div>
              <AudioUpload
                file={audioFile}
                onFileSelect={setAudioFile}
                onRecord={handleRecord}
                recording={recording}
                recordingSecondsLeft={recordingSecondsLeft}
              />
            </section>

            <button
              className="btn-primary guided-cta"
              onClick={handleAnalyze}
              disabled={!audioFile || loading}
            >
              {loading ? "Analyzing..." : "Analyze Recording"}
            </button>
          </div>

          <p className="disclaimer">
            AuscultAI pairs a Raspberry Pi stethoscope with Gemini multimodal reasoning to
            surface findings a clinician can act on at the bedside — and a trainee can learn from.
            Screening and educational use only; not a diagnostic device.
          </p>
        </motion.div>
      )}

      {view === "analysis" && (
        <motion.div
          key="analysis"
          initial={{ opacity: 0, x: 40 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: 40 }}
          transition={{ duration: 0.3, ease: "easeInOut" }}
        >
          <AnalysisView
            pipelineEvents={pipelineEvents}
            currentAgent={currentAgent}
            analysis={analysis}
            loading={loading}
            error={error}
            onBack={handleBack}
            onViewReport={handleViewReport}
            theme={theme}
            onToggleTheme={toggleTheme}
          />
        </motion.div>
      )}

      {view === "report" && (
        <motion.div
          key="report"
          initial={{ opacity: 0, x: 40 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: 40 }}
          transition={{ duration: 0.3, ease: "easeInOut" }}
        >
          <ReportView
            analysis={analysis}
            analystFindings={analystFindings}
            classifierResult={classifierResult}
            reviewerFeedback={reviewerFeedback}
            round={round}
            spectrogramUrl={spectrogramUrl}
            audioUrl={audioUrl}
            patient={patient}
            onFollowUp={handleFollowUp}
            onBack={handleBackToPipeline}
            loading={loading}
            theme={theme}
            onToggleTheme={toggleTheme}
          />
        </motion.div>
      )}
    </AnimatePresence>
  )
}

export default App
