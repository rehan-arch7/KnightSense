import { CONFIG } from './config.js';

const DEVICE_KEY = 'accessible-chess-device-id';
export function getDeviceId() {
  let id = localStorage.getItem(DEVICE_KEY);
  if (!id) { id = crypto.randomUUID(); localStorage.setItem(DEVICE_KEY, id); }
  return id;
}

export async function api(path, options = {}) {
  const response = await fetch(`${CONFIG.API_BASE}${path}`, {
    ...options,
    signal: options.signal || AbortSignal.timeout(5000),
    headers: { 'Content-Type': 'application/json', 'X-Device-ID': getDeviceId(), ...(options.headers || {}) },
  });
  if (!response.ok) throw new Error(`API ${response.status}`);
  return response.status === 204 ? null : response.json();
}

export async function capabilities() {
  try { return await api('/capabilities'); }
  catch { return { api: false, openvino_stt: false, stt_device: null }; }
}

export async function saveGame(payload) {
  try { return await api('/games/latest', { method: 'PUT', body: JSON.stringify(payload) }); }
  catch { return null; }
}

export async function saveMove(move) {
  try { return await api('/games/latest/moves', { method: 'POST', body: JSON.stringify(move) }); }
  catch { return null; }
}

export async function loadGame() {
  try { return await api('/games/latest'); }
  catch { return null; }
}

export async function getSettings() {
  try { return await api(`/settings/${getDeviceId()}`); }
  catch { return null; }
}

export async function putSettings(payload) {
  try { return await api(`/settings/${getDeviceId()}`, { method: 'PUT', body: JSON.stringify(payload) }); }
  catch { return null; }
}

export async function transcribeWav(blob) {
  const response = await fetch(`${CONFIG.API_BASE}/stt`, { method: 'POST', headers: { 'Content-Type': 'audio/wav', 'X-Device-ID': getDeviceId() }, body: blob });
  if (!response.ok) throw new Error(`Local transcription unavailable (${response.status})`);
  return response.json();
}
