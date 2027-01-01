/* Absolute Cinema — Gallery Framing & Brightness Fix (v436.25 — Side-by-Side Chapter Images) */
(function () {
  const oldStyle = document.getElementById("ac-gallery-timeline-patch-style");
  if (oldStyle) oldStyle.remove();
  const style = document.createElement("style");
  style.id = "ac-gallery-timeline-patch-style";
  style.textContent = `
    .op-gallery-card img,
    .ac-gallery-grid img,
    [data-gallery-card] img,
    [data-op-gal] img {
      width: 100%;
      height: 100%;
      object-fit: cover !important;
      object-position: center top !important;
      opacity: 1 !important;
      filter: none !important;
    }
    #vc_opCrewGallerySection {
      display: none !important;
    }
  `;
  document.head.appendChild(style);
})();
