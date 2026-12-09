import { useEffect, useRef, useState } from 'react';
import api, { errorMessage } from '../api/client';

const GSI_SRC = 'https://accounts.google.com/gsi/client';
let scriptPromise = null;

/** Load the Google Identity Services script once. */
function loadGsi() {
  if (window.google?.accounts?.id) return Promise.resolve();
  if (!scriptPromise) {
    scriptPromise = new Promise((resolve, reject) => {
      const s = document.createElement('script');
      s.src = GSI_SRC;
      s.async = true;
      s.defer = true;
      s.onload = resolve;
      s.onerror = () => {
        scriptPromise = null;
        reject(new Error('Could not load Google sign-in.'));
      };
      document.head.appendChild(s);
    });
  }
  return scriptPromise;
}

/**
 * "Sign in with Google" button. Fetches the client ID from GET /api/auth/config and
 * shows an explanatory fallback button when the server has no GOOGLE_CLIENT_ID configured.
 * `onCredential(credential)` receives Google's ID token to send to the backend.
 */
export default function GoogleSignInButton({ onCredential, onError }) {
  const ref = useRef(null);
  const [clientId, setClientId] = useState(null);
  const [state, setState] = useState('loading'); // loading | ready | disabled | error
  // Keep the latest callbacks in refs so re-renders don't re-initialise Google's button.
  const callbackRef = useRef(onCredential);
  callbackRef.current = onCredential;
  const errorRef = useRef(onError);
  errorRef.current = onError;

  useEffect(() => {
    let cancelled = false;
    api
      .get('/auth/config')
      .then((res) => {
        if (cancelled) return;
        if (res.data.google_enabled) setClientId(res.data.google_client_id);
        else setState('disabled');
      })
      .catch(() => !cancelled && setState('disabled'));
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!clientId) return;
    let cancelled = false;
    loadGsi()
      .then(() => {
        if (cancelled || !ref.current) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: (resp) => callbackRef.current(resp.credential),
          ux_mode: 'popup',
          auto_select: false,
        });
        window.google.accounts.id.renderButton(ref.current, { theme: 'outline', size: 'large', shape: 'pill', text: 'continue_with', logo_alignment: 'center', width: Math.min(400, ref.current.parentElement?.offsetWidth || 360) });
        setState('ready');
      })
      .catch((err) => {
        if (cancelled) return;
        setState('error');
        errorRef.current?.(errorMessage(err, err.message));
      });
    return () => {
      cancelled = true;
    };
  }, [clientId]);

  return (
    <div className="google-btn-wrap">
      <div ref={ref} className={state === 'ready' ? 'd-flex justify-content-center' : 'd-none'} />
      {state !== 'ready' && (
        // Our own button in Google's style: shown while Google's script loads, or when the server
        // has no GOOGLE_CLIENT_ID yet (then clicking explains why it can't be used).
        <button
          type="button"
          className="google-btn"
          disabled={state === 'loading'}
          onClick={() =>
            errorRef.current?.(
              state === 'error'
                ? 'Google sign-in could not be loaded. Check your internet connection and try again.'
                : 'Google sign-in is not configured yet. The administrator must set GOOGLE_CLIENT_ID in backend/.env (see README). Meanwhile, use email and password below.'
            )
          }
        >
          {state === 'loading' ? <span className="spinner-border spinner-border-sm text-secondary" /> : <GoogleLogo />}
          <span>Continue with Google</span>
        </button>
      )}
    </div>
  );
}

/** The multi-colour Google "G" mark (as required by Google's branding guidelines). */
export function GoogleLogo({ size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </svg>
  );
}
