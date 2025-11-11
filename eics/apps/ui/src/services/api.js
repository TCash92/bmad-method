/**
 * API service for EICS validator endpoints
 */

const API_BASE = '/api'

/**
 * Call API endpoint and handle validation errors
 */
async function apiCall(endpoint, data) {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  const result = await response.json()

  if (response.status === 422) {
    // Validation error - return the error contract
    return { error: result.detail }
  }

  if (!response.ok) {
    throw new Error(result.detail || 'API request failed')
  }

  return { data: result }
}

export async function validateCGSBPackaging(data) {
  return apiCall('/validate_cgsb_packaging', data)
}

export async function validateSchedule1Consignment(data) {
  return apiCall('/validate_schedule1_consignment', data)
}

export async function validateQDNEEQ(data) {
  return apiCall('/validate_qd_neeq', data)
}

export async function validateAuthorizationSnapshot(data) {
  return apiCall('/validate_authorization_snapshot', data)
}
