import React, { useState } from 'react'
import { validateSchedule1Consignment } from '../services/api'

export default function Schedule1Page() {
  const [formData, setFormData] = useState({
    row_id: 'Schedule1-Row3',
    sub_row: '3.1',
    special_provisions: [],
    has_pyrotechnician: false,
    quantity_neq_kg: 0,
  })

  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setFormData((prev) => ({
      ...prev,
      [name]:
        type === 'checkbox'
          ? checked
          : name === 'quantity_neq_kg'
          ? parseFloat(value) || 0
          : value,
    }))
  }

  const handleSPChange = (sp) => {
    setFormData((prev) => {
      const sps = prev.special_provisions.includes(sp)
        ? prev.special_provisions.filter((s) => s !== sp)
        : [...prev.special_provisions, sp]
      return { ...prev, special_provisions: sps }
    })
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await validateSchedule1Consignment(formData)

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
      <h2>Consignment Builder (Schedule 1)</h2>

      <div className="banner">
        <strong>Row Lock Discipline:</strong> Sub-row selector locks after first choice.
        For SP-76: requires licensed pyrotechnician and max 50 kg NEQ.
      </div>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label>Row ID</label>
          <select name="row_id" value={formData.row_id} onChange={handleChange} required>
            <option value="Schedule1-Row3">Schedule1-Row3</option>
            <option value="Schedule1-Row5">Schedule1-Row5</option>
          </select>
        </div>

        <div className="form-group">
          <label>Sub-Row</label>
          <select name="sub_row" value={formData.sub_row} onChange={handleChange} required>
            {formData.row_id === 'Schedule1-Row3' ? (
              <>
                <option value="3.1">3.1</option>
                <option value="3.2">3.2</option>
                <option value="3.3">3.3</option>
                <option value="3.9">3.9 (invalid - will fail)</option>
              </>
            ) : (
              <>
                <option value="5.1">5.1</option>
                <option value="5.2">5.2</option>
              </>
            )}
          </select>
          <span className="hint">
            Valid for {formData.row_id}:{' '}
            {formData.row_id === 'Schedule1-Row3' ? '3.1, 3.2, 3.3' : '5.1, 5.2'}
          </span>
        </div>

        <div className="form-group">
          <label>Special Provisions</label>
          <div>
            <label style={{ display: 'inline-flex', alignItems: 'center', marginRight: '1rem' }}>
              <input
                type="checkbox"
                checked={formData.special_provisions.includes('SP-76')}
                onChange={() => handleSPChange('SP-76')}
                style={{ marginRight: '0.5rem' }}
              />
              SP-76 (Pyrotechnician required)
            </label>
            <label style={{ display: 'inline-flex', alignItems: 'center' }}>
              <input
                type="checkbox"
                checked={formData.special_provisions.includes('SP-86')}
                onChange={() => handleSPChange('SP-86')}
                style={{ marginRight: '0.5rem' }}
              />
              SP-86 (Advance notification)
            </label>
          </div>
        </div>

        {formData.special_provisions.includes('SP-76') && (
          <>
            <div className="form-group">
              <label style={{ display: 'inline-flex', alignItems: 'center' }}>
                <input
                  type="checkbox"
                  name="has_pyrotechnician"
                  checked={formData.has_pyrotechnician}
                  onChange={handleChange}
                  style={{ marginRight: '0.5rem' }}
                />
                Licensed Pyrotechnician Present
              </label>
            </div>

            <div className="form-group">
              <label>Quantity NEQ (kg)</label>
              <input
                type="number"
                name="quantity_neq_kg"
                value={formData.quantity_neq_kg}
                onChange={handleChange}
                step="0.1"
                min="0"
              />
              <span className="hint">Max for SP-76: 50 kg NEQ</span>
            </div>
          </>
        )}

        <button type="submit" className="button" disabled={loading}>
          {loading ? 'Validating...' : 'Validate Consignment'}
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
            Row: {result.row_id} • Sub-row: {result.sub_row}
          </p>
          {result.special_provisions.length > 0 && (
            <p>Special Provisions: {result.special_provisions.join(', ')}</p>
          )}
          <p>Ruleset: {result.ruleset_version}</p>
          <p>Pack ID: {result.pack_id}</p>
        </div>
      )}
    </div>
  )
}
