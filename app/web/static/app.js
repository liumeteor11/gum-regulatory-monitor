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

  // In-app notifications: poll the unread count so new scheduled content appears
  // in the badge (and a toast) without requiring a manual page refresh.
  var notificationBadge = document.getElementById("notification-badge");
  if (notificationBadge) {
    var previousUnread = Number(notificationBadge.textContent || "0") || 0;
    var showNotificationToast = function (count) {
      var existing = document.querySelector(".notification-toast");
      if (existing) existing.remove();
      var toast = document.createElement("div");
      toast.className = "notification-toast";
      toast.setAttribute("role", "status");
      var text = document.createElement("span");
      text.textContent = count + " unread regulatory update" + (count === 1 ? "" : "s") + " ready in the app";
      var link = document.createElement("a");
      link.href = "/notifications";
      link.textContent = "View";
      var dismiss = document.createElement("button");
      dismiss.type = "button";
      dismiss.setAttribute("aria-label", "Dismiss notifications");
      dismiss.textContent = "×";
      dismiss.addEventListener("click", function () {
        toast.remove();
      });
      toast.appendChild(text);
      toast.appendChild(link);
      toast.appendChild(dismiss);
      document.body.appendChild(toast);
      window.setTimeout(function () {
        if (toast.isConnected) toast.remove();
      }, 20000);
    };
    window.setInterval(function () {
      fetch("/api/notifications/unread-count", { headers: { Accept: "application/json" } })
        .then(function (response) {
          return response.ok ? response.json() : null;
        })
        .then(function (data) {
          if (!data || typeof data.count !== "number") return;
          var count = data.count;
          notificationBadge.textContent = String(count);
          notificationBadge.hidden = count === 0;
          if (count > previousUnread) showNotificationToast(count);
          previousUnread = count;
        })
        .catch(function () {
          // Polling is progressive enhancement; ignore transient failures.
        });
    }, 20000);
  }

  // Destructive form confirmation (e.g. removing saved LLM settings).
  // Destructive form confirmation (e.g. removing saved LLM settings).
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
})();
