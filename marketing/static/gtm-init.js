/**
 * gtm-init.js — Official Google Tag Manager loader for GTM-MFG9R9SV.
 * External file because CSP script-src does not allow 'unsafe-inline'.
 *
 * Reuses the page's existing dataLayer (created by gtag-init.js when that
 * script runs first). Does not define gtag, so it cannot conflict with the
 * direct GA4 snippet for G-54F5NE9Y0P.
 */
(function () {
  "use strict";

  var current = document.currentScript;
  var GTM_ID =
    (current && current.getAttribute("data-gtm-id")) || "GTM-MFG9R9SV";

  window.dataLayer = window.dataLayer || [];

  (function (w, d, s, l, i) {
    w[l] = w[l] || [];
    w[l].push({ "gtm.start": new Date().getTime(), event: "gtm.js" });
    var f = d.getElementsByTagName(s)[0],
      j = d.createElement(s),
      dl = l != "dataLayer" ? "&l=" + l : "";
    j.async = true;
    j.src = "https://www.googletagmanager.com/gtm.js?id=" + i + dl;
    f.parentNode.insertBefore(j, f);
  })(window, document, "script", "dataLayer", GTM_ID);
})();
