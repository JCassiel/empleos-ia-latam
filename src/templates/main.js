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
  var groups = Array.prototype.slice.call(list.querySelectorAll(".platform-group"));
  var searchInput = document.getElementById("filter-search");
  var platformSelect = document.getElementById("filter-platform");
  var difficultySelect = document.getElementById("filter-difficulty");
  var typeSelect = document.getElementById("filter-type");
  var paySelect = document.getElementById("filter-pay");
  var resetBtn = document.getElementById("filter-reset");

  // Mostrar los controles solo cuando JS está activo; sin JS el sitio funciona igual.
  form.hidden = false;

  // Leer parámetros iniciales de la URL (p. ej. /empleos/?dificultad=sencilla).
  if (typeof window.URLSearchParams === "function") {
    var params = new window.URLSearchParams(window.location.search);
    var initDifficulty = params.get("dificultad");
    var initPlatform = params.get("plataforma");
    var initType = params.get("tipo");
    var initPay = params.get("paga");
    var initQuery = params.get("q");

    if (difficultySelect && initDifficulty) difficultySelect.value = initDifficulty;
    if (platformSelect && initPlatform) platformSelect.value = initPlatform;
    if (typeSelect && initType) typeSelect.value = initType;
    if (paySelect && initPay) paySelect.value = initPay;
    if (searchInput && initQuery) searchInput.value = initQuery;
  }

  function applyFilters() {
    var query = searchInput ? searchInput.value.trim().toLowerCase() : "";
    var selectedPlatform = platformSelect ? platformSelect.value : "";
    var selectedDifficulty = difficultySelect ? difficultySelect.value : "";
    var selectedType = typeSelect ? typeSelect.value : "";
    var selectedPay = paySelect ? paySelect.value : "";
    var visibleCount = 0;

    cards.forEach(function (card) {
      var matchesPlatform = !selectedPlatform || card.dataset.platform === selectedPlatform;
      var matchesDifficulty = !selectedDifficulty || card.dataset.difficulty === selectedDifficulty;
      var matchesType = !selectedType || card.dataset.type === selectedType;
      var matchesPay = !selectedPay || card.dataset.hasPay === selectedPay;
      var matchesQuery = !query || (card.dataset.search || "").indexOf(query) !== -1;
      var isVisible =
        matchesPlatform && matchesDifficulty && matchesType && matchesPay && matchesQuery;

      card.hidden = !isVisible;
      if (isVisible) {
        visibleCount += 1;
      }
    });

    // Ocultar encabezados de plataforma que queden sin roles visibles.
    groups.forEach(function (group) {
      var groupCards = Array.prototype.slice.call(group.querySelectorAll(".role-card"));
      var hasVisible = groupCards.some(function (card) {
        return !card.hidden;
      });
      group.hidden = !hasVisible;
    });

    if (counter) {
      counter.textContent = "Mostrando " + visibleCount + " de " + cards.length + " roles";
    }
    if (emptyState) {
      emptyState.hidden = visibleCount > 0;
    }
  }

  if (searchInput) searchInput.addEventListener("input", applyFilters);
  if (platformSelect) platformSelect.addEventListener("change", applyFilters);
  if (difficultySelect) difficultySelect.addEventListener("change", applyFilters);
  if (typeSelect) typeSelect.addEventListener("change", applyFilters);
  if (paySelect) paySelect.addEventListener("change", applyFilters);

  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (searchInput) searchInput.value = "";
      if (platformSelect) platformSelect.value = "";
      if (difficultySelect) difficultySelect.value = "";
      if (typeSelect) typeSelect.value = "";
      if (paySelect) paySelect.value = "";
      applyFilters();
    });
  }

  applyFilters();
})();
