// Progressive enhancement only: every page and form works without JavaScript.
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

  // LLM settings: provider presets fill Base URL, model suggestions and hint text.
  var settingsForm = document.querySelector("form[data-settings-form]");
  if (settingsForm) {
    var providerSelect = settingsForm.querySelector("[data-provider-select]");
    var baseUrlInput = settingsForm.querySelector("[data-base-url-input]");
    var modelInput = settingsForm.querySelector("[data-model-input]");
    var modelOptions = document.getElementById("llm-model-options");
    var hint = settingsForm.querySelector("[data-provider-hint]");

    var syncProvider = function (fillFields) {
      if (!providerSelect) return;
      var option = providerSelect.options[providerSelect.selectedIndex];
      if (!option) return;
      var models = (option.getAttribute("data-models") || "")
        .split(",")
        .map(function (item) {
          return item.trim();
        })
        .filter(Boolean);
      if (modelOptions) {
        modelOptions.replaceChildren();
        models.forEach(function (name) {
          var entry = document.createElement("option");
          entry.value = name;
          modelOptions.appendChild(entry);
        });
      }
      if (hint) hint.textContent = option.getAttribute("data-hint") || "";
      if (fillFields) {
        var presetBase = option.getAttribute("data-base-url") || "";
        var presetModel = option.getAttribute("data-default-model") || "";
        if (presetBase && baseUrlInput) baseUrlInput.value = presetBase;
        if (presetModel && modelInput) modelInput.value = presetModel;
      }
    };

    syncProvider(false);
    if (providerSelect) {
      providerSelect.addEventListener("change", function () {
        syncProvider(true);
      });
    }
  }

  // Destructive form confirmation (e.g. removing saved LLM settings).
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
})();
