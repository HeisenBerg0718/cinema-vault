/* Absolute Cinema — All-Arcs Sharp Plate & Framing Patch (v436.68) */
(function () {
  if (document.getElementById("ac-gallery-timeline-patch-style")) return;
  const style = document.createElement("style");
  style.id = "ac-gallery-timeline-patch-style";
  style.textContent = `
    .op-gallery-card img,
    .ac-gallery-grid img,
    [data-gallery-card] img,
    [data-op-gal] img,
    [data-vc-plate-query] img {
      width: 100%;
      height: 100%;
      object-fit: contain !important;
      object-position: center center !important;
      opacity: 1 !important;
      filter: none !important;
      -webkit-filter: none !important;
      image-rendering: auto !important;
    }
    #vc_opCrewGallerySection { display: none !important; }
  `;
  document.head.appendChild(style);
})();
