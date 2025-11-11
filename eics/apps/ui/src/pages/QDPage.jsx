import React, { useState } from 'react'
import { validateQDNEEQ } from '../services/api'

export default function QDPage() {
  const [formData, setFormData] = useState({
    context: 'QD',
    clause_id: 'QD-C1',
    neq_kg: 100,
    licence_reference: 'LIC-12345',
  })

  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]: name === 'neq_kg' ? parseFloat(value) || 0 : value,
    }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await validateQDNEEQ({
        ...formData,
        licence_reference: formData.licence_reference || null,
      })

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
      <h2>QD / NEEQ Calculator</h2>

      <div className="banner">
        <strong>Important:</strong> NEEQ calculations only allowed in QD context (not Transport).
        Licence reference required for QD context.
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Context</label>
          <select name="context" value={formData.context} onChange={handleChange} required>
            <option value="QD">QD (Quantity Distance)</option>
            <option value="Transport">Transport (will fail for NEEQ)</option>
          </select>
          <span className="hint">NEEQ only valid in QD context</span>
        </div>

        <div className="form-group">
          <label>QD Clause</label>
          <select name="clause_id" value={formData.clause_id} onChange={handleChange} required>
            <option value="QD-C1">QD-C1 (Standard shaped charge, factor 1.5)</option>
            <option value="QD-C2">QD-C2 (Large shaped charge, factor 2.0)</option>
            <option value="QD-C3">QD-C3 (Bulk explosives, factor 1.0)</option>
          </select>
          <span className="hint">Factor is read-only from rule pack</span>
        </div>

        <div className="form-group">
          <label>NEQ (kg)</label>
          <input
            type="number"
            name="neq_kg"
            value={formData.neq_kg}
            onChange={handleChange}
            step="0.1"
            min="0.1"
            required
          />
          <span className="hint">Net Explosive Quantity</span>
        </div>

        {formData.context === 'QD' && (
          <div className="form-group">
            <label>Licence Reference</label>
            <input
              type="text"
              name="licence_reference"
              value={formData.licence_reference}
              onChange={handleChange}
              placeholder="LIC-12345"
              required
            />
            <span className="hint">Required for QD context</span>
          </div>
        )}

        <button type="submit" className="button" disabled={loading}>
          {loading ? 'Calculating...' : 'Calculate NEEQ'}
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
          <strong>✓ Calculation Complete</strong>
          <p>Context: {result.context}</p>
          <p>Clause: {result.clause_description}</p>
          <p>
            NEQ: {result.neq_kg} kg × Factor: {result.factor} = <strong>NEEQ: {result.neeq_kg} kg</strong>
          </p>
          {result.licence_reference && <p>Licence: {result.licence_reference}</p>}
          <p>Ruleset: {result.ruleset_version}</p>
          <p>Pack ID: {result.pack_id}</p>
        </div>
      )}

      {result && result.warning && (
        <div className="warning-box">
          <strong>⚠ Warning</strong>
          <p>{result.warning}</p>
        </div>
      )}
    </div>
  )
}
