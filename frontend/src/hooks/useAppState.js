import { useReducer, useCallback } from "react"

const INITIAL_PATIENT = {
  age: "",
  sex: "",
  symptoms: "",
  medical_history: "",
  auscultation_location: "aortic area",
}

const INITIAL_STATE = {
  patient: INITIAL_PATIENT,
  audioFile: null,
  loading: false,
  error: null,
  sessionId: null,
  analysis: null,
  analystFindings: null,
  classifierResult: null,
  reviewerFeedback: null,
  round: 0,
  pipelineEvents: [],
  currentAgent: null,
  view: "input",
}

function reducer(state, action) {
  switch (action.type) {
    case "SET_PATIENT":
      return { ...state, patient: action.payload }

    case "SET_AUDIO_FILE":
      return { ...state, audioFile: action.payload }

    case "START_ANALYSIS":
      return {
        ...state,
        loading: true,
        error: null,
        analysis: null,
        analystFindings: null,
        classifierResult: null,
        reviewerFeedback: null,
        pipelineEvents: [],
        currentAgent: null,
        view: "analysis",
      }

    case "SET_SESSION_ID":
      return { ...state, sessionId: action.payload }

    case "AGENT_STARTED":
      return { ...state, currentAgent: action.payload }

    case "PIPELINE_EVENT":
      return { ...state, pipelineEvents: [...state.pipelineEvents, action.payload] }

    case "ANALYSIS_COMPLETE":
      return {
        ...state,
        analysis: action.payload.analysis || {},
        analystFindings: action.payload.analyst_findings || null,
        classifierResult: action.payload.classifier_result || null,
        reviewerFeedback: action.payload.reviewer_feedback || null,
        round: action.payload.round_number || state.round + 1,
        currentAgent: null,
        loading: false,
      }

    case "SET_ERROR":
      return {
        ...state,
        error: action.payload,
        currentAgent: null,
        loading: false,
      }

    case "SET_VIEW":
      return { ...state, view: action.payload }

    case "RESET":
      return {
        ...state,
        sessionId: null,
        analysis: null,
        analystFindings: null,
        classifierResult: null,
        reviewerFeedback: null,
        round: 0,
        error: null,
        pipelineEvents: [],
        currentAgent: null,
        view: "input",
      }

    default:
      return state
  }
}

export default function useAppState() {
  const [state, dispatch] = useReducer(reducer, INITIAL_STATE)

  const setPatient = useCallback((p) => dispatch({ type: "SET_PATIENT", payload: p }), [])
  const setAudioFile = useCallback((f) => dispatch({ type: "SET_AUDIO_FILE", payload: f }), [])
  const setError = useCallback((e) => dispatch({ type: "SET_ERROR", payload: e }), [])

  return { state, dispatch, setPatient, setAudioFile, setError }
}

export { INITIAL_PATIENT }
