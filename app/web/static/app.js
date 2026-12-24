// Progressive enhancement only: the app works without JavaScript.
(function () {
  "use strict";

  document.querySelectorAll("form.run-form").forEach(function (form) {
    form.addEventListener("submit", function () {
      var button = form.querySelector("button[type='submit']");
      if (!button || button.disabled) return;
      var label = button.getAttribute("data-pending-label") || "Working…";
      button.disabled = true;
      var span = button.querySelector("span");
      if (span) span.textContent = label;
      button.classList.add("is-pending");
    });
  });
})();
