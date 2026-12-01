// src/templates/main.js
(function () {
  "use strict";

  var form = document.getElementById("roles-filters");
  var list = document.getElementById("roles-list");
  var counter = document.getElementById("roles-counter");
  var emptyState = document.getElementById("roles-empty");

  if (!form || !list) {
    return;
  }

  var cards = Array.prototype.slice.call(list.querySelectorAll(".role-card"));
  var platformSelect = document.getElementById("filter-platform");
  var typeSelect = document.getElementById("filter-type");
  var paySelect = document.getElementById("filter-pay");
  var resetBtn = document.getElementById("filter-reset");

  // Mostrar los controles solo cuando JS está activo; sin JS el sitio funciona igual.
  form.hidden = false;

  function applyFilters() {
    var selectedPlatform = platformSelect ? platformSelect.value : "";
    var selectedType = typeSelect ? typeSelect.value : "";
    var selectedPay = paySelect ? paySelect.value : "";
    var visibleCount = 0;

    cards.forEach(function (card) {
      var matchesPlatform = !selectedPlatform || card.dataset.platform === selectedPlatform;
      var matchesType = !selectedType || card.dataset.type === selectedType;
      var matchesPay = !selectedPay || card.dataset.hasPay === selectedPay;
      var isVisible = matchesPlatform && matchesType && matchesPay;

      card.hidden = !isVisible;
      if (isVisible) {
        visibleCount += 1;
      }
    });

    if (counter) {
      counter.textContent = "Mostrando " + visibleCount + " de " + cards.length + " roles";
    }
    if (emptyState) {
      emptyState.hidden = visibleCount > 0;
    }
  }

  if (platformSelect) {
    platformSelect.addEventListener("change", applyFilters);
  }
  if (typeSelect) {
    typeSelect.addEventListener("change", applyFilters);
  }
  if (paySelect) {
    paySelect.addEventListener("change", applyFilters);
  }
  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (platformSelect) platformSelect.value = "";
      if (typeSelect) typeSelect.value = "";
      if (paySelect) paySelect.value = "";
      applyFilters();
    });
  }
})();
