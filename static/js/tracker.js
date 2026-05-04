/**
 * static/js/tracker.js
 * ====================
 * Implicit feedback tracker for the travel recommender system.
 *
 * Signals collected
 * -----------------
 *  dwell_time    — seconds a destination card is visible in viewport
 *  wishlist      — save / unsave action
 *  share         — share button click
 *  ctr           — click-through on a recommendation card
 *  booking_intent — "Book Now" button click
 *
 * All events are batched in memory and flushed to POST /api/events
 * every FLUSH_INTERVAL ms, or immediately on page unload.
 *
 * Usage
 * -----
 * Include this script once in base.html (after Bootstrap JS).
 * It auto-initialises on DOMContentLoaded.
 *
 * Manual calls (from other scripts):
 *   Tracker.wishlist(destId, "added")
 *   Tracker.share(destId, "whatsapp")
 *   Tracker.bookingIntent(destId)
 *   Tracker.ctr(destId, position)
 */

const Tracker = (() => {
  // ── Config ──────────────────────────────────────────────────────────────────
  const ENDPOINT      = "/api/events";
  const FLUSH_INTERVAL = 10_000;   // ms — flush batch every 10 s
  const MIN_DWELL_MS  = 1_500;     // ignore views shorter than 1.5 s
  const MAX_DWELL_S   = 300;       // cap dwell at 5 min to avoid outliers

  // ── State ───────────────────────────────────────────────────────────────────
  let queue       = [];            // pending events
  let dwellTimers = {};            // { destId: { startMs, observer } }
  let userId      = null;          // set from data-user-id on <body>
  let sessionId   = _sessionId();

  // ── Helpers ─────────────────────────────────────────────────────────────────
  function _sessionId() {
    let sid = sessionStorage.getItem("_tid");
    if (!sid) {
      sid = Math.random().toString(36).slice(2) + Date.now().toString(36);
      sessionStorage.setItem("_tid", sid);
    }
    return sid;
  }

  function _now() { return Date.now(); }

  function _push(event_type, destination_id, extra = {}) {
    queue.push({
      event_type,
      destination_id: destination_id ? Number(destination_id) : null,
      user_id:        userId,
      session_id:     sessionId,
      page_url:       location.pathname,
      ts:             new Date().toISOString(),
      ...extra,
    });
  }

  // ── Flush ────────────────────────────────────────────────────────────────────
  function flush(sync = false) {
    if (!queue.length) return;
    const payload = JSON.stringify({ events: queue.splice(0) });

    if (sync && navigator.sendBeacon) {
      // sendBeacon works during page unload
      navigator.sendBeacon(ENDPOINT, new Blob([payload], { type: "application/json" }));
      return;
    }
    fetch(ENDPOINT, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    payload,
      keepalive: true,
    }).catch(() => {});   // fire-and-forget
  }

  setInterval(flush, FLUSH_INTERVAL);
  window.addEventListener("pagehide", () => flush(true));
  window.addEventListener("beforeunload", () => flush(true));

  // ── Dwell time (IntersectionObserver) ────────────────────────────────────────
  function _startDwell(destId, el) {
    if (dwellTimers[destId]) return;
    dwellTimers[destId] = { startMs: _now(), el };
  }

  function _stopDwell(destId) {
    const t = dwellTimers[destId];
    if (!t) return;
    const ms = _now() - t.startMs;
    delete dwellTimers[destId];
    if (ms < MIN_DWELL_MS) return;
    const seconds = Math.min(Math.round(ms / 1000), MAX_DWELL_S);
    _push("dwell_time", destId, { dwell_seconds: seconds });
  }

  function _observeCards() {
    if (!("IntersectionObserver" in window)) return;

    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        const destId = entry.target.dataset.destId;
        if (!destId) return;
        if (entry.isIntersecting) {
          _startDwell(destId, entry.target);
        } else {
          _stopDwell(destId);
        }
      });
    }, { threshold: 0.5 });   // 50% of card must be visible

    // Observe all destination cards present now and added later
    function observeAll() {
      document.querySelectorAll("[data-dest-id]").forEach(el => observer.observe(el));
    }
    observeAll();

    // Re-observe when new cards are injected (e.g. quick recommend results)
    new MutationObserver(observeAll).observe(document.body, {
      childList: true, subtree: true
    });
  }

  // ── Click-through rate ───────────────────────────────────────────────────────
  function _observeCTR() {
    document.addEventListener("click", e => {
      const card = e.target.closest("[data-dest-id][data-rec-position]");
      if (!card) return;
      _push("ctr", card.dataset.destId, {
        position:   Number(card.dataset.recPosition),
        rec_source: card.dataset.recSource || "unknown",
      });
    });
  }

  // ── Booking intent ───────────────────────────────────────────────────────────
  function _observeBooking() {
    document.addEventListener("click", e => {
      const btn = e.target.closest("[data-book-dest]");
      if (!btn) return;
      _push("booking_intent", btn.dataset.bookDest, {
        button_label: btn.textContent.trim().slice(0, 40),
      });
    });
  }

  // ── Init ─────────────────────────────────────────────────────────────────────
  function init() {
    userId = document.body.dataset.userId || null;
    _observeCards();
    _observeCTR();
    _observeBooking();
  }

  document.addEventListener("DOMContentLoaded", init);

  // ── Public API ────────────────────────────────────────────────────────────────
  return {
    /** Call when user saves/unsaves a destination */
    wishlist(destId, action = "added") {
      _push("wishlist", destId, { action });
      flush();
    },

    /** Call when user clicks a share button */
    share(destId, platform = "generic") {
      _push("share", destId, { platform });
      flush();
    },

    /** Call when user clicks Book Now */
    bookingIntent(destId) {
      _push("booking_intent", destId);
      flush();
    },

    /** Call when a recommendation card is clicked */
    ctr(destId, position = 0, source = "unknown") {
      _push("ctr", destId, { position, rec_source: source });
      flush();
    },

    /** Manually flush the queue */
    flush,
  };
})();

// Make globally available
window.Tracker = Tracker;
