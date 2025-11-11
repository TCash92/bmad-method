import React, { useState } from 'react'
import { validateCGSBPackaging } from '../services/api'

export default function PackagingPage() {
  const [formData, setFormData] = useState({
    un_code: 'UN0042',
    ep_code: 'EP101',
    outer_un_code: '4G',
    outer_gross_mass_kg: 30,
    inner_units: 10,
    inner_neq_kg_each: 2.5,
  })

  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: name.includes('kg') || name.includes('units') ? parseFloat(value) || 0 : value,
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await validateCGSBPackaging(formData)

      if (response.error) {
        setError(response.error)
      } else {
        setResult(response.data)
      }
    } catch (err) {
      setError({
        family: 'CLIENT_ERROR',
        code: 'NETWORK_ERROR',
        message: err.message,
        evidence_pointer: '',
        ruleset_version: '',
        signature: '',
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page">
      <h2>Pack Builder (CGSB-43.151)</h2>

      <div className="banner">
        <strong>EP101 Requirements:</strong> UN0042 only allows outer codes 4G, 1A2 with max gross mass 30 kg
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>UN Code</label>
          <input
            type="text"
            name="un_code"
            value={formData.un_code}
            onChange={handleChange}
            placeholder="UN0042"
            pattern="UN\d{4}"
            required
          />
          <span className="hint">Format: UN####</span>
        </div>

        <div className="form-group">
          <label>EP/CEP Code</label>
          <input
            type="text"
            name="ep_code"
            value={formData.ep_code}
            onChange={handleChange}
            placeholder="EP101"
            required
          />
          <span className="hint">Example: EP101, CEP01</span>
        </div>

        <div className="form-group">
          <label>Outer Package Code</label>
          <select
            name="outer_un_code"
            value={formData.outer_un_code}
            onChange={handleChange}
            required
          >
            <option value="4G">4G</option>
            <option value="1A2">1A2</option>
            <option value="1H2">1H2 (will fail for EP101)</option>
          </select>
          <span className="hint">Allowed for EP101: 4G, 1A2</span>
        </div>

        <div className="form-group">
          <label>Outer Gross Mass (kg)</label>
          <input
            type="number"
            name="outer_gross_mass_kg"
            value={formData.outer_gross_mass_kg}
            onChange={handleChange}
            step="0.1"
            min="0"
            required
          />
          <span className="hint">Max for EP101: 30 kg</span>
        </div>

        <div className="form-group">
          <label>Inner Units</label>
          <input
            type="number"
            name="inner_units"
            value={formData.inner_units}
            onChange={handleChange}
            min="1"
            required
          />
        </div>

        <div className="form-group">
          <label>Inner NEQ per Unit (kg)</label>
          <input
            type="number"
            name="inner_neq_kg_each"
            value={formData.inner_neq_kg_each}
            onChange={handleChange}
            step="0.1"
            min="0"
            required
          />
        </div>

        <button type="submit" className="button" disabled={loading}>
          {loading ? 'Validating...' : 'Validate Packaging'}
        </button>
      </form>

      {error && (
        <div className="error-box">
          <strong>
            {error.family} • {error.code}
          </strong>
          <p>{error.message}</p>
          {error.evidence_pointer && (
            <p>
              <em>Field: {error.evidence_pointer}</em>
            </p>
          )}
          {error.ruleset_version && <p>Ruleset: {error.ruleset_version}</p>}
        </div>
      )}

      {result && (
        <div className="success-box">
          <strong>✓ Validation Passed</strong>
          <p>
            EP/CEP: {result.ep_cep_id} • UN Code: {result.un_code}
          </p>
          <p>Total NEQ: {result.total_neq_kg} kg</p>
          <p>Ruleset: {result.ruleset_version}</p>
          <p>Pack ID: {result.pack_id}</p>
        </div>
      )}
    </div>
  )
}
