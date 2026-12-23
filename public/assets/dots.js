/* One shared scroll drift for every purple dot pattern on the site.
   Each block moves from -40px to +40px as it travels through the viewport. */
(() => {
  const AMPLITUDE = 40;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  const dots = [...document.querySelectorAll(".dotted-pattern")];
  if (!dots.length) return;
  let queued = false;
  function update() {
    queued = false;
    const vh = window.innerHeight;
    for (const el of dots) {
      const current = parseFloat(el.dataset.dotShift || "0");
      const rect = el.getBoundingClientRect();
      if (!rect.height) continue;
      const top = rect.top - current; // measure the untransformed position
      const progress = Math.min(1, Math.max(0, (vh - top) / (vh + rect.height)));
      const shift = reduce.matches ? 0 : Math.round((progress * 2 - 1) * AMPLITUDE * 10) / 10;
      el.dataset.dotShift = shift;
      el.style.setProperty("--dot-shift", shift + "px");
    }
  }
  const request = () => { if (!queued) { queued = true; requestAnimationFrame(update); } };
  addEventListener("scroll", request, { passive: true });
  addEventListener("resize", request);
  addEventListener("load", request);
  reduce.addEventListener?.("change", request);
  request();
})();
