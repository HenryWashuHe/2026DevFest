import { useRef, useState } from "react"
import { Upload, FileAudio, X, Mic } from "lucide-react"

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function AudioUpload({ file, onFileSelect, onRecord, recording, recordingSecondsLeft }) {
  const inputRef = useRef(null)
  const [dragOver, setDragOver] = useState(false)

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped && (dropped.name.endsWith(".wav") || dropped.type.startsWith("audio/"))) {
      onFileSelect(dropped)
    }
  }

  const handleChange = (e) => {
    const selected = e.target.files[0]
    if (selected) onFileSelect(selected)
  }

  // Uploaded file state
  if (file) {
    return (
      <div className="au-file">
        <div className="au-file-icon"><FileAudio size={18} /></div>
        <div className="au-file-info">
          <span className="au-file-name">{file.name}</span>
          <span className="au-file-size">{formatSize(file.size)}</span>
        </div>
        <button className="au-file-clear" onClick={() => onFileSelect(null)} type="button">
          <X size={14} />
        </button>
      </div>
    )
  }

  // Recording in progress state
  if (recording) {
    return (
      <div className="au-recording">
        <div className="au-recording-pulse" />
        <div className="au-recording-info">
          <span className="au-recording-label">Recording...</span>
          <span className="au-recording-countdown">{recordingSecondsLeft}s remaining</span>
        </div>
        <span className="au-recording-hint">Place stethoscope on chest</span>
      </div>
    )
  }

  // Default idle state
  return (
    <div className="au-wrapper">
      <div
        className={`au-drop ${dragOver ? "drag-over" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDrop={handleDrop}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".wav,audio/*"
          onChange={handleChange}
          style={{ display: "none" }}
        />
        <Upload size={20} className="au-drop-icon" />
        <span className="au-drop-text">Drop WAV file or <u>browse</u></span>
        <span className="au-drop-hint">.wav files only</span>
      </div>

      {onRecord && (
        <button className="au-record-btn" onClick={onRecord} type="button">
          <Mic size={15} />
          Record Live (15s)
        </button>
      )}
    </div>
  )
}
