import { useState, useCallback } from "react"
import { X } from "lucide-react"

const COMMON_SYMPTOMS = [
  "Chest pain", "Shortness of breath", "Dizziness", "Palpitations",
  "Fatigue", "Syncope", "Cough", "Wheezing", "Edema",
]

const COMMON_HISTORY = [
  "Hypertension", "Diabetes", "Heart failure", "COPD",
  "Asthma", "Atrial fibrillation", "Valve disease", "Prior surgery",
]

const SEX_OPTIONS = ["Male", "Female", "Other"]

function TagChips({ suggestions, value, onChange, placeholder }) {
  const [inputValue, setInputValue] = useState("")
  const tags = value ? value.split(",").map((t) => t.trim()).filter(Boolean) : []

  const addTag = useCallback((tag) => {
    const cleaned = tag.trim()
    if (!cleaned) return
    const lower = cleaned.toLowerCase()
    if (tags.some((t) => t.toLowerCase() === lower)) return
    const updated = [...tags, cleaned].join(", ")
    onChange(updated)
  }, [tags, onChange])

  const removeTag = useCallback((index) => {
    const updated = tags.filter((_, i) => i !== index).join(", ")
    onChange(updated)
  }, [tags, onChange])

  const handleKeyDown = useCallback((e) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault()
      addTag(inputValue)
      setInputValue("")
    }
    if (e.key === "Backspace" && inputValue === "" && tags.length > 0) {
      removeTag(tags.length - 1)
    }
  }, [inputValue, tags, addTag, removeTag])

  const unusedSuggestions = suggestions.filter(
    (s) => !tags.some((t) => t.toLowerCase() === s.toLowerCase())
  )

  return (
    <div className="tc">
      <div className="tc-tags-input">
        {tags.map((tag, i) => (
          <span key={i} className="tc-tag">
            {tag}
            <button type="button" className="tc-tag-x" onClick={() => removeTag(i)}>
              <X size={10} />
            </button>
          </span>
        ))}
        <input
          className="tc-input"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={tags.length === 0 ? placeholder : "Add more..."}
        />
      </div>
      {unusedSuggestions.length > 0 && (
        <div className="tc-suggestions">
          {unusedSuggestions.map((s) => (
            <button key={s} type="button" className="tc-chip" onClick={() => addTag(s)}>
              + {s}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

export default function PatientForm({ patient, onChange }) {
  const update = (field, value) => {
    onChange({ ...patient, [field]: value })
  }

  return (
    <div className="pf">
      {/* Age + Sex row */}
      <div className="pf-row">
        <div className="pf-field">
          <label className="pf-label">Age</label>
          <input
            className="pf-input"
            type="number"
            min="0"
            max="150"
            placeholder="e.g. 45"
            value={patient.age}
            onChange={(e) => {
              const raw = e.target.value
              update("age", raw === "" ? "" : parseInt(raw, 10))
            }}
          />
        </div>
        <div className="pf-field" style={{ flex: 1.5 }}>
          <label className="pf-label">Sex</label>
          <div className="pf-pills">
            {SEX_OPTIONS.map((s) => (
              <button
                key={s}
                type="button"
                className={`pf-pill ${patient.sex === s.toLowerCase() ? "active" : ""}`}
                onClick={() => update("sex", s.toLowerCase())}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Symptoms — tag chips */}
      <div className="pf-field">
        <label className="pf-label">Symptoms</label>
        <TagChips
          suggestions={COMMON_SYMPTOMS}
          value={patient.symptoms}
          onChange={(val) => update("symptoms", val)}
          placeholder="Type or select symptoms..."
        />
      </div>

      {/* Medical History — tag chips */}
      <div className="pf-field">
        <label className="pf-label">Medical History</label>
        <TagChips
          suggestions={COMMON_HISTORY}
          value={patient.medical_history}
          onChange={(val) => update("medical_history", val)}
          placeholder="Type or select conditions..."
        />
      </div>
    </div>
  )
}
