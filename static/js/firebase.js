// ── Replace the values below with your actual Firebase config ────────────────
import { initializeApp }                          from "https://www.gstatic.com/firebasejs/10.12.0/firebase-app.js";
import { getAuth, createUserWithEmailAndPassword,
         signInWithEmailAndPassword, signOut,
         GoogleAuthProvider, signInWithPopup }    from "https://www.gstatic.com/firebasejs/10.12.0/firebase-auth.js";

const firebaseConfig = {
  apiKey:            "AIzaSyCrWAMSQIdRBx4JnLucyGymd-D-M2-B8hI",
  authDomain:        "travelrecommander.firebaseapp.com",
  projectId:         "travelrecommander",
  storageBucket:     "travelrecommander.firebasestorage.app",
  messagingSenderId: "883124321784",
  appId:             "1:883124321784:web:5ede33307cb90c04192a0d",
  measurementId:     "G-NHKS0PXN8V"
};

const firebaseApp = initializeApp(firebaseConfig);
const auth        = getAuth(firebaseApp);

// ── Register ──────────────────────────────────────────────────────────────────
async function firebaseRegister(name, email, password) {
  const cred    = await createUserWithEmailAndPassword(auth, email, password);
  const idToken = await cred.user.getIdToken();
  const res     = await fetch("/api/auth/register", {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify({ idToken, name })
  });
  return res.json();
}

// ── Login ─────────────────────────────────────────────────────────────────────
async function firebaseLogin(email, password) {
  const cred    = await signInWithEmailAndPassword(auth, email, password);
  const idToken = await cred.user.getIdToken();
  const res     = await fetch("/api/auth/session", {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify({ idToken })
  });
  return res.json();
}

// ── Logout ────────────────────────────────────────────────────────────────────
async function firebaseLogout() {
  await signOut(auth);
  window.location.href = "/logout";   // clears Flask session too
}

// ── Google Sign-In ───────────────────────────────────────────────────────────
async function firebaseGoogleSignIn() {
  const provider = new GoogleAuthProvider();
  provider.setCustomParameters({ prompt: "select_account" });
  const cred    = await signInWithPopup(auth, provider);
  const idToken = await cred.user.getIdToken();
  const name    = cred.user.displayName || cred.user.email.split("@")[0];
  const res     = await fetch("/api/auth/google", {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify({ idToken, name })
  });
  return res.json();
}

export { firebaseRegister, firebaseLogin, firebaseLogout, firebaseGoogleSignIn };
