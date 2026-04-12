import { useEffect, useCallback } from "react"
import { motion, AnimatePresence } from "framer-motion"
import { X, ZoomIn } from "lucide-react"

export default function SpectrogramLightbox({ isOpen, onClose, spectrogramUrl, findings }) {
  const handleKeyDown = useCallback((e) => {
    if (e.key === "Escape") onClose()
  }, [onClose])

  useEffect(() => {
    if (isOpen) {
      document.addEventListener("keydown", handleKeyDown)
      document.body.style.overflow = "hidden"
    }
    return () => {
      document.removeEventListener("keydown", handleKeyDown)
      document.body.style.overflow = ""
    }
  }, [isOpen, handleKeyDown])

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="lightbox-overlay"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.2 }}
          onClick={onClose}
        >
          <motion.div
            className="lightbox-content"
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            exit={{ scale: 0.9, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeOut" }}
            onClick={(e) => e.stopPropagation()}
          >
            <button className="lightbox-close" onClick={onClose} type="button">
              <X size={18} />
            </button>

            <div className="lightbox-image-wrap">
              <img src={spectrogramUrl} alt="Spectrogram — Full View" />
            </div>

            {findings?.summary && (
              <div className="lightbox-summary">
                <p>{findings.summary}</p>
              </div>
            )}

            {/* Legend */}
            <div className="lightbox-legend">
              <span className="lightbox-legend-item">
                <span className="lightbox-dot" style={{ background: "rgba(16,185,129,0.8)" }} />
                Normal
              </span>
              <span className="lightbox-legend-item">
                <span className="lightbox-dot" style={{ background: "rgba(239,68,68,0.8)" }} />
                Abnormal
              </span>
              <span className="lightbox-legend-item">
                <span className="lightbox-dot" style={{ background: "rgba(245,158,11,0.8)" }} />
                Artifact
              </span>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

export function ExpandHint({ onClick }) {
  return (
    <button
      type="button"
      className="spectrogram-expand-hint"
      onClick={(e) => {
        e.stopPropagation()
        onClick?.()
      }}
    >
      <ZoomIn size={13} />
      <span>Click to expand</span>
    </button>
  )
}
