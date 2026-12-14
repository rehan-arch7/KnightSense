export const CONFIG = Object.freeze({
  APP_NAME: 'Chess Game',
  KEYS: { NEXT: 'KeyF', REPEAT: 'KeyJ' },
  CHORD_WINDOW_MS: 150,
  SPEECH: { rate: 0.95, volume: 1, lang: 'en-IN' },
  STT_MODE: 'auto',
  API_BASE: import.meta.env?.VITE_API_BASE || '/api',
  CONFIRM_TIMEOUT_MS: 8000,
  MATCH_CONFIDENT: 0.85,
  MATCH_ASK_CONFIRM: 0.6,
  LISTEN_BUFFER_MS: 1200,
});
