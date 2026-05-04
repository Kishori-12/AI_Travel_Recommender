// ── Navbar scroll effect ─────────────────────────────────────────────────────
window.addEventListener("scroll", () => {
  document.getElementById("mainNav")?.classList.toggle("scrolled", window.scrollY > 50);
});

// ── Newsletter subscription ──────────────────────────────────────────────────
document.getElementById("footerSubscribe")?.addEventListener("click", () => {
  const email = document.getElementById("footerEmail").value.trim();
  const msg   = document.getElementById("newsletterMsg");
  if (!email) return;

  fetch("/api/newsletter", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email })
  })
    .then(r => r.json())
    .then(data => {
      msg.textContent = data.message || data.error;
      msg.className   = data.message ? "small mt-2 text-success" : "small mt-2 text-danger";
      if (data.message) document.getElementById("footerEmail").value = "";
    });
});

// ── Page view tracking ────────────────────────────────────────────────────────
// Fires on every /destination/<id> page — writes to Firestore for trending.py
// AND to SQLite events DB via tracker.js (dwell_time auto-tracked by observer).
(function trackPageView() {
  const match = window.location.pathname.match(/^\/destination\/(\d+)/);
  if (!match) return;
  const destId = +match[1];

  // Legacy Firestore track (trending model)
  fetch("/api/track", {
    method:  "POST",
    headers: { "Content-Type": "application/json" },
    body:    JSON.stringify({ destination_id: destId, event: "view" }),
  }).catch(() => {});

  // New SQLite event tracker — mark the hero image as a trackable card
  const hero = document.querySelector(".dd-hero");
  if (hero && !hero.dataset.destId) {
    hero.dataset.destId = destId;
  }
})();

// ── Wishlist toggle (global helper used by all pages) ────────────────────────
// Wraps the API call and fires a Tracker.wishlist() event.
window.globalToggleWishlist = function(destId, btnEl) {
  fetch(`/api/wishlist/${destId}`, { method: "POST" })
    .then(r => r.json())
    .then(data => {
      const added = data.status === "added";

      // Update button icon if provided
      if (btnEl) {
        const icon = btnEl.querySelector("i");
        if (icon) {
          icon.className = added
            ? "bi bi-bookmark-fill text-primary"
            : "bi bi-bookmark text-primary";
        }
      }

      // Fire implicit feedback event
      if (window.Tracker) Tracker.wishlist(destId, added ? "added" : "removed");

      // Toast
      const t = document.createElement("div");
      t.className   = "toast-msg";
      t.textContent = added ? "📌 Saved to Wishlist!" : "🗑️ Removed from Wishlist";
      document.body.appendChild(t);
      setTimeout(() => t.remove(), 2500);
    });
};

// ── Share button tracking ─────────────────────────────────────────────────────
// Attach to any element with data-share-dest and data-share-platform
document.addEventListener("click", e => {
  const btn = e.target.closest("[data-share-dest]");
  if (!btn || !window.Tracker) return;
  Tracker.share(btn.dataset.shareDest, btn.dataset.sharePlatform || "generic");
});

// ── Booking intent tracking ───────────────────────────────────────────────────
// Attach to any element with data-book-dest
document.addEventListener("click", e => {
  const btn = e.target.closest("[data-book-dest]");
  if (!btn || !window.Tracker) return;
  Tracker.bookingIntent(btn.dataset.bookDest);
});

// ── Recommendation CTR tracking ───────────────────────────────────────────────
// Attach data-dest-id, data-rec-position, data-rec-source to recommendation cards
// The tracker.js IntersectionObserver handles dwell_time automatically.
// CTR is fired when the card (or a child link) is clicked.
document.addEventListener("click", e => {
  const card = e.target.closest("[data-dest-id][data-rec-position]");
  if (!card || !window.Tracker) return;
  Tracker.ctr(
    card.dataset.destId,
    Number(card.dataset.recPosition),
    card.dataset.recSource || "unknown"
  );
});
