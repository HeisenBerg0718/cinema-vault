/* Absolute Cinema — Fast Gallery Framing & Brightness Patch (v436.28) */
(function () {
  if (document.getElementById("ac-gallery-timeline-patch-style")) return;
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
    #vc_opCrewGallerySection { display: none !important; }
  `;
  document.head.appendChild(style);
})();
