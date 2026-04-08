import { Heart, Wind } from "lucide-react"

const LOCATIONS = [
  { value: "aortic area", label: "Aortic", short: "AO" },
  { value: "pulmonic area", label: "Pulmonic", short: "PU" },
  { value: "erb's point", label: "Erb's Point", short: "EP" },
  { value: "tricuspid area", label: "Tricuspid", short: "TR" },
  { value: "mitral area", label: "Mitral", short: "MI" },
  { value: "left lung base", label: "L Lung Base", short: "LB" },
  { value: "right lung base", label: "R Lung Base", short: "RB" },
]

const SEX_OPTIONS = ["Male", "Female", "Other"]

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

      {/* Symptoms */}
      <div className="pf-field">
        <label className="pf-label">Symptoms</label>
        <textarea
          className="pf-textarea"
          value={patient.symptoms}
          onChange={(e) => update("symptoms", e.target.value)}
          placeholder="chest pain, shortness of breath, dizziness..."
          rows={2}
        />
      </div>

      {/* Medical History */}
      <div className="pf-field">
        <label className="pf-label">Medical History</label>
        <textarea
          className="pf-textarea"
          value={patient.medical_history}
          onChange={(e) => update("medical_history", e.target.value)}
          placeholder="hypertension, diabetes, prior surgery..."
          rows={2}
        />
      </div>

      {/* Auscultation Location */}
      <div className="pf-field">
        <label className="pf-label">
          <Heart size={12} style={{ display: "inline", verticalAlign: "-1px" }} /> Auscultation Location
        </label>
        <div className="pf-locs">
          {LOCATIONS.map((loc) => (
            <button
              key={loc.value}
              type="button"
              className={`pf-loc ${patient.auscultation_location === loc.value ? "active" : ""}`}
              onClick={() => update("auscultation_location", loc.value)}
            >
              <span className="pf-loc-short">{loc.short}</span>
              <span className="pf-loc-name">{loc.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
