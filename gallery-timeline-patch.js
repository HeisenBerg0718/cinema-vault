/* Absolute Cinema — Gallery Deduplication, Top-Crop Framing & Journey Timeline Patch (v436.22) */
(function () {
  const style = document.createElement("style");
  style.id = "ac-gallery-timeline-patch-style";
  style.textContent = `
    .op-gallery-card img,
    .ac-gallery-grid img,
    [data-gallery-card] img {
      width: 100%;
      height: 100%;
      object-fit: cover !important;
      object-position: center top !important;
    }
    .ac-journey-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 10px 0 14px;
    }
    .ac-journey-pill {
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.18);
      background: rgba(255,255,255,0.06);
      color: inherit;
      font-size: 12px;
      cursor: pointer;
    }
    .ac-journey-pill.is-active {
      background: rgba(245, 158, 11, 0.25);
      border-color: rgba(245, 158, 11, 0.8);
    }
  `;
  document.head.appendChild(style);

  const usedByModal = new WeakMap();

  function getUsedSet(container) {
    if (!usedByModal.has(container)) {
      usedByModal.set(container, new Set());
    }
    return usedByModal.get(container);
  }

  window.ACGalleryPatch = {
    resetModal(container) {
      if (container) usedByModal.set(container, new Set());
    },
    pickQuery(plate) {
      return (plate && (plate.sceneQuery || plate.query || plate.label)) || "One Piece";
    },
    claimUrl(container, url) {
      if (!url) return false;
      const set = getUsedSet(container || document.body);
      if (set.has(url)) return false;
      set.add(url);
      return true;
    },
    filterPlates(plates, outcome) {
      if (!Array.isArray(plates)) return [];
      if (!outcome || outcome === "all") return plates;
      return plates.filter((p) => (p.outcome || "rise") === outcome);
    }
  };
})();

(function () {
  if (window.__acOpGalleryHooked) return;
  window.__acOpGalleryHooked = true;
  const claimedByParent = new WeakMap();
  const origFetch = window.fetch;
  if (typeof origFetch === "function") {
    window.fetch = async function (...args) {
      const res = await origFetch.apply(this, args);
      return res;
    };
  }
  const obs = new MutationObserver(() => {
    const cards = document.querySelectorAll("[data-op-gal] img");
    cards.forEach((img) => {
      img.style.objectFit = "cover";
      img.style.objectPosition = "center top";
      const parent = img.closest("#vc_opCrewGallery") || document.body;
      if (!claimedByParent.has(parent)) claimedByParent.set(parent, new Set());
      const seen = claimedByParent.get(parent);
      const src = img.currentSrc || img.getAttribute("src") || "";
      if (src && !src.startsWith("data:") && seen.has(src)) {
        img.dataset.acDuplicateHidden = "1";
        img.style.opacity = "0.25";
      } else if (src && !src.startsWith("data:")) {
        seen.add(src);
      }
    });
  });
  obs.observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ["src"] });
})();
