import { useState, useEffect, useRef, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import {
  Mic, AudioWaveform, BarChart3, Cpu, Stethoscope, Brain,
  ShieldCheck, GitMerge, BookOpen, Check, Loader2, X,
} from "lucide-react"

const NW = 180

const NODES = [
  {
    id: "audio", label: "Audio Input", type: "data", color: "#a08060",
    Icon: Mic, desc: "WAV recording from digital stethoscope",
    detail: { format: "WAV 16-bit PCM", sampleRate: "4000-44100 Hz", source: "MEMS mic / uploaded file" },
  },
  {
    id: "dsp", label: "DSP Processing", type: "process", color: "#b8886e",
    Icon: AudioWaveform, desc: "Bandpass filter + spectral gate noise reduction",
    detail: { filter: "Butterworth 4th order, 20-2000 Hz", noiseReduction: "Spectral gating (STFT)", library: "SciPy + NumPy" },
  },
  {
    id: "spectrogram", label: "Mel Spectrogram", type: "process", color: "#c99a7a",
    Icon: BarChart3, desc: "128-bin mel-frequency spectrogram image",
    detail: { nMels: "128 bins", fftSize: "2048", hopLength: "512", fmax: "2000 Hz", colormap: "Magma", library: "librosa" },
  },
  {
    id: "cnn", label: "CNN Classifier", type: "model", color: "#c96442",
    Icon: Cpu, desc: "PhysioNet-trained heart sound classifier",
    detail: { architecture: "4x Conv2D + BatchNorm + GlobalAvgPool + Dense(64)", accuracy: "96.2% test (see caveat)", training: "5,940 samples (PhysioNet CinC 2016)", format: "TFLite (978 KB)", runtime: "ai-edge-litert" },
  },
  {
    id: "analyst", label: "Analyst Agent", type: "agent", color: "#d97757",
    Icon: Stethoscope, desc: "Blinded spectrogram analysis — no patient info",
    detail: { model: "Gemini 2.5 Flash", role: "Analyze spectrogram patterns, murmur shape, timing", input: "Spectrogram image only (blinded)", output: "Findings with bounding box coordinates" },
  },
  {
    id: "rag", label: "RAG Knowledge Base", type: "data", color: "#7a9e8c",
    Icon: BookOpen, desc: "FAISS vector search over 61 clinical documents",
    detail: { method: "Semantic retrieval (Gemini embeddings + FAISS)", documents: "61 (33 cardiac, 12 pulmonary, 16 differential)", sources: "AHA/ACC 2020-2024, Bates' 13th ed, Braunwald's 12th ed, ESC 2021, ICBHI 2017", retrieval: "Top-8 relevant docs per query, cosine similarity" },
  },
  {
    id: "reasoner", label: "Reasoner Agent", type: "agent", color: "#8a7a5e",
    Icon: Brain, desc: "Combines findings + patient context + guidelines",
    detail: { model: "Gemini 2.5 Flash", role: "Build differential diagnosis from all evidence", input: "Analyst findings + CNN result + patient context + RAG guidelines", output: "Ranked differential with reasoning chains" },
  },
  {
    id: "reviewer", label: "Reviewer Agent", type: "agent", color: "#c4993c",
    Icon: ShieldCheck, desc: "Adversarial check for biases & missed conditions",
    detail: { model: "Gemini 2.5 Flash", role: "Check anchoring, availability, confirmation bias", input: "Proposed differential + spectrogram", output: "Biases detected, missed conditions, red flags" },
  },
  {
    id: "synthesizer", label: "Synthesizer Agent", type: "agent", color: "#5a9a6e",
    Icon: GitMerge, desc: "Merges all analyses into final unified report",
    detail: { model: "Gemini 2.5 Flash", role: "Produce final diagnosis, SOAP note, education", input: "All agent outputs + reviewer feedback", output: "Differential, SOAP, explanation, follow-ups" },
  },
]

const EDGES = [
  { from: "audio",       to: "dsp",          label: "raw audio" },
  { from: "dsp",         to: "spectrogram",   label: "filtered" },
  { from: "spectrogram", to: "cnn",           label: "mel image" },
  { from: "spectrogram", to: "analyst",       label: "image" },
  { from: "cnn",         to: "reasoner",      label: "prediction" },
  { from: "analyst",     to: "reasoner",      label: "findings" },
  { from: "rag",         to: "reasoner",      label: "top-8 docs" },
  { from: "reasoner",    to: "reviewer",      label: "diagnosis" },
  { from: "reviewer",    to: "synthesizer",   label: "feedback" },
]

const AGENT_IDS = ["analyst", "reasoner", "reviewer", "synthesizer"]

const INIT_POS = {
  audio:       { x: 40,  y: 20  },
  dsp:         { x: 40,  y: 210 },
  spectrogram: { x: 40,  y: 400 },
  cnn:         { x: 330, y: 400 },
  analyst:     { x: 330, y: 170 },
  rag:         { x: 620, y: 20  },
  reasoner:    { x: 620, y: 210 },
  reviewer:    { x: 620, y: 420 },
  synthesizer: { x: 910, y: 290 },
}

const TYPE_LABELS = { data: "DATA", process: "PROCESS", model: "MODEL", agent: "AGENT" }

function bezierPath(x1, y1, x2, y2) {
  const dx = Math.abs(x2 - x1) * 0.4
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`
}

export default function PipelineVisualizer({ events, currentAgent }) {
  const containerRef = useRef(null)
  const [positions, setPositions] = useState(INIT_POS)
  const [zoom, setZoom] = useState(0.75)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const [centered, setCentered] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const [selected, setSelected] = useState(null)
  const dragRef = useRef(null)
  const panRef = useRef(null)
  const timerRef = useRef(null)

  // Auto-center pipeline in canvas on mount
  useEffect(() => {
    if (centered) return
    const el = containerRef.current
    if (!el) return

    const doCenter = () => {
      const canvasW = el.clientWidth
      const canvasH = el.clientHeight
      if (canvasW === 0 || canvasH === 0) return

      const xs = Object.values(INIT_POS).map(p => p.x)
      const ys = Object.values(INIT_POS).map(p => p.y)
      const nodeH = 100
      const contentW = Math.max(...xs) + NW - Math.min(...xs)
      const contentH = Math.max(...ys) + nodeH - Math.min(...ys)
      const minX = Math.min(...xs)
      const minY = Math.min(...ys)

      const fitZoom = Math.min(
        (canvasW - 60) / contentW,
        (canvasH - 60) / contentH,
        1.0
      )
      const z = Math.max(0.45, Math.min(fitZoom, 0.85))

      const panX = (canvasW - contentW * z) / 2 - minX * z
      const panY = (canvasH - contentH * z) / 2 - minY * z

      setZoom(z)
      setPan({ x: panX, y: panY })
      setCentered(true)
    }

    // Use ResizeObserver to wait for layout
    const observer = new ResizeObserver(() => {
      if (el.clientHeight > 0) {
        doCenter()
        observer.disconnect()
      }
    })
    observer.observe(el)
    return () => observer.disconnect()
  }, [centered])

  useEffect(() => {
    if (currentAgent) {
      setElapsed(0)
      timerRef.current = setInterval(() => setElapsed(e => e + 1), 1000)
    }
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
  }, [currentAgent])

  const completedAgents = new Set()
  const agentPreviews = {}
  for (const evt of events) {
    if (evt.status === "completed" && evt.agent !== "pipeline") {
      completedAgents.add(evt.agent)
      if (evt.data?.preview) agentPreviews[evt.agent] = evt.data.preview
    }
  }

  // "prepare" maps to audio+dsp+spectrogram+cnn all at once
  const prepDone = completedAgents.has("prepare")
  const derivedDone = new Set(completedAgents)
  if (prepDone) {
    derivedDone.add("audio"); derivedDone.add("dsp"); derivedDone.add("spectrogram"); derivedDone.add("cnn"); derivedDone.add("rag")
    if (agentPreviews["prepare"]) agentPreviews["cnn"] = agentPreviews["prepare"]
  }
  const totalAgentSteps = AGENT_IDS.length
  const doneAgentSteps = AGENT_IDS.filter(id => completedAgents.has(id)).length + (prepDone ? 1 : 0)
  const allDone = doneAgentSteps >= 5 && !currentAgent

  const isNodeActive = (id) => {
    if (currentAgent === "prepare" && ["audio","dsp","spectrogram","cnn"].includes(id)) return true
    return currentAgent === id
  }
  const isNodeDone = (id) => derivedDone.has(id)

  // ── Drag / Pan / Zoom ──
  const handlePointerDown = useCallback((e, nodeId) => {
    e.stopPropagation()
    setSelected(nodeId)
    dragRef.current = { nodeId, startX: e.clientX, startY: e.clientY, origX: positions[nodeId].x, origY: positions[nodeId].y }
    const onMove = (ev) => {
      if (!dragRef.current) return
      setPositions(prev => ({
        ...prev,
        [dragRef.current.nodeId]: {
          x: dragRef.current.origX + (ev.clientX - dragRef.current.startX) / zoom,
          y: dragRef.current.origY + (ev.clientY - dragRef.current.startY) / zoom,
        },
      }))
    }
    const onUp = () => { dragRef.current = null; window.removeEventListener("pointermove", onMove); window.removeEventListener("pointerup", onUp) }
    window.addEventListener("pointermove", onMove)
    window.addEventListener("pointerup", onUp)
  }, [positions, zoom])

  const handleCanvasPan = useCallback((e) => {
    if (dragRef.current) return
    setSelected(null)
    panRef.current = { startX: e.clientX, startY: e.clientY, origX: pan.x, origY: pan.y }
    const onMove = (ev) => {
      if (!panRef.current) return
      setPan({ x: panRef.current.origX + (ev.clientX - panRef.current.startX), y: panRef.current.origY + (ev.clientY - panRef.current.startY) })
    }
    const onUp = () => { panRef.current = null; window.removeEventListener("pointermove", onMove); window.removeEventListener("pointerup", onUp) }
    window.addEventListener("pointermove", onMove)
    window.addEventListener("pointerup", onUp)
  }, [pan])

  const handleWheel = useCallback((e) => {
    e.preventDefault()
    setZoom(z => Math.min(2, Math.max(0.35, z - e.deltaY * 0.001)))
  }, [])

  useEffect(() => {
    const el = containerRef.current
    if (!el) return
    el.addEventListener("wheel", handleWheel, { passive: false })
    return () => el.removeEventListener("wheel", handleWheel)
  }, [handleWheel])

  const getEdgePoints = (fromId, toId) => {
    const f = positions[fromId], t = positions[toId]
    const fc = { x: f.x + NW / 2, y: f.y + 50 }, tc = { x: t.x + NW / 2, y: t.y + 50 }
    let x1, y1, x2, y2
    if (Math.abs(tc.x - fc.x) > Math.abs(tc.y - fc.y)) {
      x1 = tc.x > fc.x ? f.x + NW : f.x; y1 = fc.y; x2 = tc.x > fc.x ? t.x : t.x + NW; y2 = tc.y
    } else {
      x1 = fc.x; y1 = tc.y > fc.y ? f.y + 100 : f.y; x2 = tc.x; y2 = tc.y > fc.y ? t.y : t.y + 100
    }
    return { x1, y1, x2, y2 }
  }

  const selectedNode = NODES.find(n => n.id === selected)

  return (
    <div className="pv-wrap">
      <div className="pv-header">
        <div className="pv-header-left">
          <h2>Diagnostic Pipeline</h2>
          {currentAgent && (
            <span className="pv-live-badge"><span className="pv-live-dot" />{NODES.find(a => a.id === currentAgent)?.label || currentAgent}...</span>
          )}
          {allDone && <span className="pv-done-badge"><Check size={11} /> Complete</span>}
        </div>
        <span className="pv-zoom-label">{Math.round(zoom * 100)}%</span>
      </div>

      <div className="pv-main">
        {/* Canvas */}
        <div ref={containerRef} className="pv-canvas" onPointerDown={handleCanvasPan}>
          <svg className="pv-grid" width="100%" height="100%">
            <defs>
              <pattern id="pv-dots" width="24" height="24" patternUnits="userSpaceOnUse"
                patternTransform={`translate(${pan.x % 24},${pan.y % 24}) scale(${zoom})`}>
                <circle cx="12" cy="12" r="0.7" fill="#f0ece4" opacity="0.05" />
              </pattern>
            </defs>
            <rect width="100%" height="100%" fill="url(#pv-dots)" />
          </svg>

          <div className="pv-layer" style={{ transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`, transformOrigin: "0 0" }}>
            <svg style={{ position: "absolute", inset: 0, width: 1200, height: 650, overflow: "visible" }}>
              {EDGES.map((edge) => {
                const { x1, y1, x2, y2 } = getEdgePoints(edge.from, edge.to)
                const path = bezierPath(x1, y1, x2, y2)
                const done = isNodeDone(edge.from)
                const active = isNodeDone(edge.from) && isNodeActive(edge.to)
                const midX = (x1 + x2) / 2, midY = (y1 + y2) / 2
                const fromNode = NODES.find(n => n.id === edge.from)
                const toNode = NODES.find(n => n.id === edge.to)
                return (
                  <g key={`${edge.from}-${edge.to}`}>
                    <path d={path} fill="none" stroke={done ? fromNode?.color || "#5a5753" : "#2e2b29"} strokeWidth={done ? 1.5 : 1} strokeDasharray={done ? "none" : "5 4"} opacity={done ? 0.6 : 0.2} />
                    {active && (
                      <circle r="3" fill={toNode?.color || "#fff"} opacity="0.8">
                        <animateMotion dur="1.2s" repeatCount="indefinite" path={path} />
                      </circle>
                    )}
                    <text x={midX} y={midY - 4} textAnchor="middle" fontSize="7.5" fontWeight="500" fontFamily="inherit" fill={done ? "#6e6b64" : "#3a3735"}>{edge.label}</text>
                  </g>
                )
              })}
            </svg>

            {NODES.map((node) => {
              const pos = positions[node.id]
              const active = isNodeActive(node.id)
              const done = isNodeDone(node.id)
              const pending = !done && !active
              const isSel = selected === node.id
              const { Icon, color } = node
              return (
                <div
                  key={node.id}
                  className={`pv-node ${active ? "active" : ""} ${done ? "complete" : ""} ${pending ? "pending" : ""} ${isSel ? "selected" : ""}`}
                  style={{ left: pos.x, top: pos.y, width: NW, "--nc": color }}
                  onPointerDown={(e) => handlePointerDown(e, node.id)}
                >
                  {active && <div className="pv-node-glow" />}
                  <div className="pv-node-accent" style={{ background: pending ? "var(--bg-surface-overlay)" : color }} />
                  <div className="pv-node-body">
                    <div className="pv-node-top">
                      <div className="pv-node-icon" style={{ background: pending ? "var(--bg-card)" : `${color}15`, color: pending ? "var(--text-muted)" : color }}>
                        {done ? <Check size={13} strokeWidth={3} /> : active ? <Loader2 size={13} className="pv-spin" /> : <Icon size={13} />}
                      </div>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div className="pv-node-label">{node.label}</div>
                        <span className="pv-node-type" style={{ color: pending ? "var(--text-muted)" : color }}>{TYPE_LABELS[node.type]}</span>
                      </div>
                      {active && <span className="pv-node-timer" style={{ color }}>{elapsed}s</span>}
                    </div>
                    <div className="pv-node-desc">{node.desc}</div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Detail panel */}
        <AnimatePresence>
          {selectedNode && (
            <motion.div
              className="pv-detail"
              key={selectedNode.id}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              transition={{ duration: 0.2 }}
            >
              <div className="pv-detail-head">
                <selectedNode.Icon size={16} color={selectedNode.color} />
                <div>
                  <div className="pv-detail-title">{selectedNode.label}</div>
                  <span className="pv-node-type" style={{ color: selectedNode.color }}>{TYPE_LABELS[selectedNode.type]}</span>
                </div>
                <button className="pv-detail-close" onClick={() => setSelected(null)}><X size={14} /></button>
              </div>
              <p className="pv-detail-desc">{selectedNode.desc}</p>
              <div className="pv-detail-grid">
                {Object.entries(selectedNode.detail).map(([k, v]) => (
                  <div key={k} className="pv-detail-row">
                    <span className="pv-detail-key">{k.replace(/([A-Z])/g, " $1")}</span>
                    <span className="pv-detail-val">{v}</span>
                  </div>
                ))}
              </div>
              {agentPreviews[selectedNode.id] && (
                <div className="pv-detail-preview">
                  <div className="pv-detail-key" style={{ marginBottom: 4 }}>Output Preview</div>
                  {Object.entries(agentPreviews[selectedNode.id]).filter(([,v]) => v != null).map(([k, v]) => (
                    <div key={k} className="pv-detail-row">
                      <span className="pv-detail-key">{k}</span>
                      <span className="pv-detail-val">{String(v)}</span>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <div className="pv-progress">
        <div className="pv-progress-fill" style={{
          width: `${Math.min(100, (doneAgentSteps / 5) * 100)}%`,
          background: allDone ? "linear-gradient(90deg, #a08060, #c96442, #d97757, #c4993c, #5a9a6e)" : "linear-gradient(90deg, #a08060, #c96442, #d97757)",
        }} />
      </div>
    </div>
  )
}
