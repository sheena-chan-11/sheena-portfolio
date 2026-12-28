/* Recreate the portfolio's section-by-section slide-in without hiding content
   when scripts, IntersectionObserver, or motion are unavailable. */
(() => {
  const main = document.querySelector(".step-case");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  if (!main || reduce.matches || !("IntersectionObserver" in window)) return;

  // Keep headings, body copy and cards independent, so a long section can
  // reveal as it is read instead of appearing all at once.
  const targets = [...main.querySelectorAll([
    ".step-intro-layout > div:first-child",
    ".step-project-facts",
    ".step-section-heading",
    ".step-shell > .step-lede",
    ".step-question",
    ".step-research-count",
    ".step-research-evidence figcaption",
    ".step-findings-heading",
    ".step-insight",
    ".step-storyboards figcaption",
    ".step-concept > div",
    ".step-testing-copy",
    ".step-reflection"
  ].join(","))];
  if (!targets.length) return;

  const pending = new Set();
  const reveal = (element) => {
    if (!pending.delete(element)) return;
    element.classList.remove("step-reveal--pending");
    observer.unobserve(element);
  };
  const revealImmediately = (element) => {
    reveal(element);
    element.classList.remove("step-reveal");
  };
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      // If someone jumps past a section, do not leave it hidden on return.
      if (entry.isIntersecting || entry.boundingClientRect.bottom <= 0) {
        reveal(entry.target);
      }
    }
  }, { threshold: 0 });

  try {
    for (const target of targets) {
      pending.add(target);
      target.classList.add("step-reveal", "step-reveal--pending");
      observer.observe(target);
    }
  } catch (_) {
    observer.disconnect();
    for (const target of targets) target.classList.remove("step-reveal--pending");
    return;
  }

  // IntersectionObserver may not report elements skipped by a large scroll
  // jump. Release those above the viewport, while leaving future content ready.
  let queued = false;
  const onScroll = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => {
      queued = false;
      for (const target of pending) {
        if (target.getBoundingClientRect().bottom <= 0) reveal(target);
      }
      if (!pending.size) window.removeEventListener("scroll", onScroll);
    });
  };
  window.addEventListener("scroll", onScroll, { passive: true });

  // Never conceal a keyboard focus target inside a pending block.
  main.addEventListener("focusin", (event) => {
    const pending = event.target.closest(".step-reveal--pending");
    if (pending) revealImmediately(pending);
  });
  const revealHashTarget = () => {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (_) { return; }
    const target = id && document.getElementById(id);
    const pending = target && target.closest(".step-reveal--pending");
    if (pending) revealImmediately(pending);
  };
  window.addEventListener("hashchange", revealHashTarget);
  revealHashTarget();
  reduce.addEventListener?.("change", (event) => {
    if (!event.matches) return;
    observer.disconnect();
    for (const target of targets) target.classList.remove("step-reveal--pending");
    pending.clear();
    window.removeEventListener("scroll", onScroll);
  });
})();
