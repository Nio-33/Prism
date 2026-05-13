"use client";

/**
 * Ambient hero background — embeds a live Brik tool as a full-bleed iframe
 * behind the landing-page content.
 *
 *  - `pointer-events: none` so the iframe doesn't intercept clicks/scroll
 *    that should hit our overlaid hero (URL input, etc.)
 *  - Dark gradient + radial vignette on top so the headline stays readable
 *    no matter what the iframe is showing
 *  - `loading="lazy"` so the iframe doesn't block first paint
 *
 * Tradeoff: this loads several MB of third-party JS from brik.space. If it
 * ever feels heavy, swap back to a static poster image (it's just an <img>
 * with the same overlay).
 */
const BRIK_URL =
  "https://brik.space/ToolViewer?slug=rso-prnt-molibwfg";

export function HeroBackdrop() {
  return (
    <div
      aria-hidden="true"
      className="fixed inset-0 overflow-hidden pointer-events-none -z-10"
    >
      <iframe
        src={BRIK_URL}
        title=""
        loading="lazy"
        className="absolute inset-0 w-full h-full border-0"
        style={{
          pointerEvents: "none",
          // Slight scale to crop any chrome the embedded tool might render
          transform: "scale(1.05)",
          transformOrigin: "center",
        }}
        // Sandbox what the embed can do — allows scripts (needed for the
        // animation) but blocks navigation, popups, form submission, etc.
        sandbox="allow-scripts allow-same-origin"
      />
      {/* Dark overlay so the headline stays readable */}
      <div className="absolute inset-0 bg-ink/65" />
      <div
        className="absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(10,10,15,0) 0%, rgba(10,10,15,0.7) 65%, rgba(10,10,15,1) 100%)",
        }}
      />
    </div>
  );
}
