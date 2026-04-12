import { useRef, useState, useEffect, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { Activity, Play, Pause, Volume2 } from "lucide-react"

const SIGNIFICANCE_COLORS = {
  abnormal: { border: "rgba(239, 68, 68, 0.85)", bg: "rgba(239, 68, 68, 0.15)", text: "#ef4444", glow: "rgba(239, 68, 68, 0.3)" },
  artifact: { border: "rgba(245, 158, 11, 0.85)", bg: "rgba(245, 158, 11, 0.15)", text: "#f59e0b", glow: "rgba(245, 158, 11, 0.3)" },
  normal: { border: "rgba(16, 185, 129, 0.7)", bg: "rgba(16, 185, 129, 0.1)", text: "#10b981", glow: "rgba(16, 185, 129, 0.2)" },
}

/* Filter out annotations that cover too much of the graph */
function filterFindings(findings) {
  if (!findings) return []
  return findings.filter(f => {
    if (!f.region) return false
    const { time_start, time_end, freq_low, freq_high } = f.region
    const timeSpan = (time_end - time_start)
    const freqSpan = (freq_high - freq_low)
    // Reject boxes covering >70% of BOTH axes (useless full-graph boxes)
    if (timeSpan > 70 && freqSpan > 70) return false
    // Reject boxes with zero or negative size
    if (timeSpan <= 0 || freqSpan <= 0) return false
    return true
  }).map(f => {
    // Clamp overly wide boxes to max 50% of each axis
    const { time_start, time_end, freq_low, freq_high } = f.region
    const timeSpan = time_end - time_start
    const freqSpan = freq_high - freq_low
    const clampedRegion = { ...f.region }

    if (timeSpan > 50) {
      const center = (time_start + time_end) / 2
      clampedRegion.time_start = Math.max(0, center - 25)
      clampedRegion.time_end = Math.min(100, center + 25)
    }
    if (freqSpan > 60 && f.significance !== "artifact") {
      const center = (freq_low + freq_high) / 2
      clampedRegion.freq_low = Math.max(0, center - 30)
      clampedRegion.freq_high = Math.min(100, center + 30)
    }
    return { ...f, region: clampedRegion }
  })
}

function OverlayBox({ finding, containerSize, isHovered, isActive, onHover, onLeave, onClick }) {
  if (!finding.region || !containerSize.width) return null

  const { time_start, time_end, freq_low, freq_high } = finding.region
  const colors = SIGNIFICANCE_COLORS[finding.significance] || SIGNIFICANCE_COLORS.normal

  const left = (time_start / 100) * containerSize.width
  const width = ((time_end - time_start) / 100) * containerSize.width
  const top = ((100 - freq_high) / 100) * containerSize.height
  const height = ((freq_high - freq_low) / 100) * containerSize.height

  return (
    <motion.div
      onMouseEnter={onHover}
      onMouseLeave={onLeave}
      onClick={onClick}
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{
        opacity: 1,
        scale: isActive ? 1.03 : 1,
      }}
      transition={{ duration: 0.3 }}
      style={{
        position: "absolute",
        left,
        top,
        width: Math.max(width, 8),
        height: Math.max(height, 8),
        border: `2px solid ${colors.border}`,
        background: (isHovered || isActive) ? colors.bg : `${colors.bg.replace(/[\d.]+\)$/, "0.05)")}`,
        borderRadius: 4,
        cursor: "pointer",
        transition: "background 0.2s, box-shadow 0.2s",
        zIndex: (isHovered || isActive) ? 10 : 1,
        boxShadow: (isHovered || isActive) ? `0 0 14px ${colors.glow}, inset 0 0 10px ${colors.glow}` : "none",
      }}
    >
      {/* Animated corner markers */}
      <div style={{ position: "absolute", top: -1, left: -1, width: 6, height: 6, borderTop: `2px solid ${colors.border}`, borderLeft: `2px solid ${colors.border}`, borderRadius: "2px 0 0 0" }} />
      <div style={{ position: "absolute", top: -1, right: -1, width: 6, height: 6, borderTop: `2px solid ${colors.border}`, borderRight: `2px solid ${colors.border}`, borderRadius: "0 2px 0 0" }} />
      <div style={{ position: "absolute", bottom: -1, left: -1, width: 6, height: 6, borderBottom: `2px solid ${colors.border}`, borderLeft: `2px solid ${colors.border}`, borderRadius: "0 0 0 2px" }} />
      <div style={{ position: "absolute", bottom: -1, right: -1, width: 6, height: 6, borderBottom: `2px solid ${colors.border}`, borderRight: `2px solid ${colors.border}`, borderRadius: "0 0 2px 0" }} />

      {/* Label */}
      <span style={{
        position: "absolute",
        top: -22,
        left: 0,
        fontSize: "0.6rem",
        fontWeight: 700,
        color: colors.text,
        background: "var(--bg-card)",
        padding: "2px 6px",
        borderRadius: 4,
        whiteSpace: "nowrap",
        boxShadow: "0 1px 4px rgba(0,0,0,0.15)",
        border: `1px solid ${colors.border}`,
        letterSpacing: "0.02em",
      }}>
        {finding.label || finding.finding?.slice(0, 25)}
      </span>

      {/* Tooltip on hover */}
      <AnimatePresence>
        {isHovered && (
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 4 }}
            style={{
              position: "absolute",
              bottom: "calc(100% + 28px)",
              left: "50%",
              transform: "translateX(-50%)",
              background: "var(--bg-card)",
              border: "1px solid var(--border)",
              borderRadius: 8,
              padding: "10px 14px",
              fontSize: "0.78rem",
              color: "var(--text)",
              maxWidth: 280,
              minWidth: 180,
              boxShadow: "0 8px 24px rgba(0,0,0,0.15)",
              zIndex: 20,
              lineHeight: 1.5,
            }}
          >
            <div style={{ fontWeight: 600, marginBottom: 4, fontSize: "0.82rem" }}>{finding.label}</div>
            <div style={{ color: "var(--text-secondary)", fontSize: "0.75rem" }}>{finding.finding}</div>
            {finding.measured_evidence && (
              <div style={{ color: "var(--text-muted)", fontSize: "0.68rem", marginTop: 4, fontStyle: "italic" }}>
                {finding.measured_evidence}
              </div>
            )}
            <div style={{
              marginTop: 6,
              display: "inline-flex",
              alignItems: "center",
              gap: 4,
              fontSize: "0.65rem",
              color: colors.text,
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.05em",
              padding: "2px 6px",
              borderRadius: 4,
              background: colors.bg,
            }}>
              <span style={{ width: 5, height: 5, borderRadius: "50%", background: colors.text }} />
              {finding.significance}
            </div>
            {/* Arrow */}
            <div style={{
              position: "absolute",
              bottom: -5,
              left: "50%",
              transform: "translateX(-50%) rotate(45deg)",
              width: 10,
              height: 10,
              background: "var(--bg-card)",
              borderRight: "1px solid var(--border)",
              borderBottom: "1px solid var(--border)",
            }} />
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

function formatTime(sec) {
  if (!isFinite(sec) || sec < 0) return "0:00"
  const m = Math.floor(sec / 60)
  const s = Math.floor(sec % 60)
  return `${m}:${s.toString().padStart(2, "0")}`
}

export default function AnnotatedSpectrogram({ spectrogramUrl, findings, audioUrl }) {
  const containerRef = useRef(null)
  const audioRef = useRef(null)
  const [containerSize, setContainerSize] = useState({ width: 0, height: 0 })
  const [hoveredIndex, setHoveredIndex] = useState(null)
  const [imageLoaded, setImageLoaded] = useState(false)
  const [imageError, setImageError] = useState(false)
  const [isPlaying, setIsPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const playheadPct = duration > 0 ? (currentTime / duration) * 100 : 0

  const handleImageLoad = (e) => {
    const img = e.target
    setContainerSize({ width: img.clientWidth, height: img.clientHeight })
    setImageLoaded(true)
  }

  useEffect(() => {
    const handleResize = () => {
      if (containerRef.current) {
        const img = containerRef.current.querySelector("img")
        if (img) setContainerSize({ width: img.clientWidth, height: img.clientHeight })
      }
    }
    window.addEventListener("resize", handleResize)
    return () => window.removeEventListener("resize", handleResize)
  }, [])

  // Audio element wiring
  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return
    const onTime = () => setCurrentTime(audio.currentTime)
    const onMeta = () => setDuration(audio.duration || 0)
    const onPlay = () => setIsPlaying(true)
    const onPause = () => setIsPlaying(false)
    const onEnd = () => setIsPlaying(false)
    audio.addEventListener("timeupdate", onTime)
    audio.addEventListener("loadedmetadata", onMeta)
    audio.addEventListener("play", onPlay)
    audio.addEventListener("pause", onPause)
    audio.addEventListener("ended", onEnd)
    return () => {
      audio.removeEventListener("timeupdate", onTime)
      audio.removeEventListener("loadedmetadata", onMeta)
      audio.removeEventListener("play", onPlay)
      audio.removeEventListener("pause", onPause)
      audio.removeEventListener("ended", onEnd)
    }
  }, [audioUrl])

  const togglePlay = useCallback(() => {
    const audio = audioRef.current
    if (!audio) return
    if (audio.paused) audio.play().catch(() => {})
    else audio.pause()
  }, [])

  const seekToPct = useCallback((pct) => {
    const audio = audioRef.current
    if (!audio || !isFinite(audio.duration)) return
    audio.currentTime = Math.max(0, Math.min(audio.duration, (pct / 100) * audio.duration))
  }, [])

  const playFindingRegion = useCallback((finding) => {
    const audio = audioRef.current
    if (!audio || !finding?.region || !isFinite(audio.duration)) return
    const startPct = finding.region.time_start ?? 0
    audio.currentTime = Math.max(0, (startPct / 100) * audio.duration)
    audio.play().catch(() => {})
  }, [])

  const handleProgressClick = useCallback((e) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const pct = ((e.clientX - rect.left) / rect.width) * 100
    seekToPct(pct)
  }, [seekToPct])

  const rawFindings = findings?.spectrogram_findings || []
  const spectrogramFindings = filterFindings(rawFindings)
  const filteredCount = rawFindings.length - spectrogramFindings.length
  const hasFindings = spectrogramFindings.length > 0

  // A box is "active" when the playhead is within its time range and audio is playing
  const isBoxActive = (finding) => {
    if (!isPlaying || !finding?.region) return false
    const { time_start, time_end } = finding.region
    return playheadPct >= time_start && playheadPct <= time_end
  }

  return (
    <div className="spectrogram-container">
      <div ref={containerRef} className="spectrogram-image-wrap">
        {!imageLoaded && !imageError && (
          <div className="spectrogram-skeleton">
            <motion.div
              className="spectrogram-skeleton-shimmer"
              animate={{ x: ["-100%", "100%"] }}
              transition={{ duration: 1.5, repeat: Infinity, ease: "easeInOut" }}
            />
            <Activity size={24} color="var(--text-muted)" style={{ position: "absolute", top: "50%", left: "50%", transform: "translate(-50%, -50%)" }} />
          </div>
        )}

        <img
          src={spectrogramUrl}
          alt="Mel Spectrogram"
          className="spectrogram-image"
          style={{ opacity: imageLoaded ? 1 : 0 }}
          onLoad={handleImageLoad}
          onError={() => setImageError(true)}
        />

        {imageLoaded && spectrogramFindings.map((finding, i) => (
          <OverlayBox
            key={i}
            finding={finding}
            containerSize={containerSize}
            isHovered={hoveredIndex === i}
            isActive={isBoxActive(finding)}
            onHover={() => setHoveredIndex(i)}
            onLeave={() => setHoveredIndex(null)}
            onClick={(e) => {
              e.stopPropagation()
              playFindingRegion(finding)
            }}
          />
        ))}

        {/* Playhead cursor */}
        {audioUrl && imageLoaded && duration > 0 && (
          <div
            style={{
              position: "absolute",
              top: 0,
              bottom: 0,
              left: `${playheadPct}%`,
              width: 2,
              background: "linear-gradient(180deg, rgba(90,154,110,0) 0%, #5a9a6e 20%, #5a9a6e 80%, rgba(90,154,110,0) 100%)",
              boxShadow: "0 0 8px rgba(90,154,110,0.6)",
              pointerEvents: "none",
              zIndex: 5,
              transition: "left 0.08s linear",
            }}
          />
        )}
      </div>

      {/* Audio Player Bar */}
      {audioUrl && (
        <div className="spectrogram-audio-player">
          <audio ref={audioRef} src={audioUrl} preload="metadata" />
          <button
            type="button"
            className="spectrogram-audio-btn"
            onClick={(e) => { e.stopPropagation(); togglePlay() }}
            aria-label={isPlaying ? "Pause" : "Play"}
          >
            {isPlaying ? <Pause size={14} /> : <Play size={14} />}
          </button>
          <span className="spectrogram-audio-time">{formatTime(currentTime)}</span>
          <div
            className="spectrogram-audio-progress"
            onClick={(e) => { e.stopPropagation(); handleProgressClick(e) }}
            role="slider"
            aria-label="Audio progress"
            aria-valuenow={Math.round(playheadPct)}
          >
            <div
              className="spectrogram-audio-progress-fill"
              style={{ width: `${playheadPct}%` }}
            />
          </div>
          <span className="spectrogram-audio-time">{formatTime(duration)}</span>
          <Volume2 size={13} style={{ color: "var(--text-muted)", flexShrink: 0 }} />
        </div>
      )}

      {/* Meta info bar */}
      <div className="spectrogram-meta-bar">
        <div className="spectrogram-legend">
          {Object.entries(SIGNIFICANCE_COLORS).map(([key, colors]) => (
            <div key={key} className="spectrogram-legend-item">
              <span style={{
                width: 8,
                height: 8,
                borderRadius: 2,
                background: colors.bg,
                border: `1.5px solid ${colors.border}`,
                display: "inline-block",
                flexShrink: 0,
              }} />
              <span style={{ textTransform: "capitalize" }}>{key}</span>
            </div>
          ))}
        </div>

        {hasFindings && (
          <span className="spectrogram-finding-count">
            {spectrogramFindings.length} finding{spectrogramFindings.length !== 1 ? "s" : ""} annotated
            {filteredCount > 0 && ` (${filteredCount} broad region${filteredCount !== 1 ? "s" : ""} hidden)`}
          </span>
        )}
      </div>

      {/* Quality / rhythm / artifact badges */}
      {findings && (
        <div className="spectrogram-badges">
          {findings.sound_quality && (
            <motion.span className="spectrogram-badge" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }}>
              <span className="spectrogram-badge-dot" style={{ background: "#5a9a6e" }} />
              Quality: {findings.sound_quality}
            </motion.span>
          )}
          {findings.heart_rhythm && (
            <motion.span className="spectrogram-badge" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.1 }}>
              <span className="spectrogram-badge-dot" style={{ background: "#8a7a5e" }} />
              Rhythm: {findings.heart_rhythm}
            </motion.span>
          )}
          {(findings.artifacts_detected || []).length > 0 && (
            <motion.span className="spectrogram-badge warning" initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.2 }}>
              <span className="spectrogram-badge-dot" style={{ background: "#c4993c" }} />
              Artifacts: {findings.artifacts_detected.length}
            </motion.span>
          )}
        </div>
      )}
    </div>
  )
}
