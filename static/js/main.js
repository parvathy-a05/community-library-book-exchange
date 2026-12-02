/* Book Exchange Hub – interactions. Everything degrades gracefully without JS. */
(function () {
  "use strict";
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* Loading screen */
  var loader = document.getElementById("page-loader");
  function hideLoader() { if (loader) { loader.classList.add("hide"); } }
  window.addEventListener("load", function () { setTimeout(hideLoader, reduceMotion ? 0 : 250); });
  setTimeout(hideLoader, 2500);

  /* Navbar shadow on scroll */
  var nav = document.querySelector(".site-nav");
  function onScroll() { if (nav) { nav.classList.toggle("scrolled", window.scrollY > 20); } }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();

  /* Scroll reveal */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !reduceMotion) {
    var revealObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("is-visible"); revealObs.unobserve(entry.target); }
      });
    }, { threshold: 0.12 });
    revealEls.forEach(function (el, i) { el.style.transitionDelay = (i % 4) * 70 + "ms"; revealObs.observe(el); });
  } else { revealEls.forEach(function (el) { el.classList.add("is-visible"); }); }

  /* Animated counters */
  function runCounter(el) {
    var target = parseInt(el.getAttribute("data-count"), 10) || 0;
    if (reduceMotion || target === 0) { el.textContent = target.toLocaleString(); return; }
    var start = null, duration = 1400;
    function step(ts) {
      if (!start) { start = ts; }
      var p = Math.min((ts - start) / duration, 1);
      el.textContent = Math.floor((1 - Math.pow(1 - p, 3)) * target).toLocaleString();
      if (p < 1) { requestAnimationFrame(step); } else { el.textContent = target.toLocaleString(); }
    }
    requestAnimationFrame(step);
  }
  var counters = document.querySelectorAll("[data-count]");
  if ("IntersectionObserver" in window) {
    var cObs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { runCounter(e.target); cObs.unobserve(e.target); } });
    }, { threshold: 0.4 });
    counters.forEach(function (c) { cObs.observe(c); });
  } else { counters.forEach(runCounter); }

  /* Auto-dismiss alerts */
  document.querySelectorAll(".toast-zone .alert").forEach(function (alertEl) {
    setTimeout(function () {
      if (window.bootstrap) { bootstrap.Alert.getOrCreateInstance(alertEl).close(); }
    }, 6000);
  });

  /* ISBN check (mirrors the server-side validation; the server always re-checks) */
  function validIsbn(raw) {
    var s = raw.replace(/[\s-]/g, "").toUpperCase(), i, sum = 0;
    if (/^\d{9}[\dX]$/.test(s)) {
      for (i = 0; i < 10; i++) { sum += (10 - i) * (s[i] === "X" ? 10 : parseInt(s[i], 10)); }
      return sum % 11 === 0;
    }
    if (/^\d{13}$/.test(s)) {
      for (i = 0; i < 13; i++) { sum += parseInt(s[i], 10) * (i % 2 === 0 ? 1 : 3); }
      return sum % 10 === 0;
    }
    return false;
  }

  function showFieldError(input, message) {
    var box = input.parentNode.querySelector(".js-error");
    if (!box) { box = document.createElement("div"); box.className = "invalid-feedback d-block js-error"; input.insertAdjacentElement("afterend", box); }
    box.textContent = message;
  }
  function clearFieldError(input) { var box = input.parentNode.querySelector(".js-error"); if (box) { box.remove(); } }

  /* Image checks + preview */
  var ALLOWED = [".jpg", ".jpeg", ".png", ".webp"], MAX = 2 * 1024 * 1024;
  function imageProblem(file) {
    var name = file.name.toLowerCase(), ext = name.slice(name.lastIndexOf("."));
    if (ALLOWED.indexOf(ext) === -1) { return "Unsupported file type. Please upload a JPG, JPEG, PNG or WEBP image."; }
    if (file.size > MAX) { return "This image is " + (file.size / 1048576).toFixed(1) + " MB. The maximum is 2 MB."; }
    return "";
  }
  document.querySelectorAll("[data-avatar-input]").forEach(function (input) {
    input.addEventListener("change", function () {
      var file = input.files && input.files[0], preview = document.getElementById(input.id + "_preview");
      var problem = file ? imageProblem(file) : "";
      input.setCustomValidity(problem);
      if (problem) { input.classList.add("is-invalid"); showFieldError(input, problem); return; }
      input.classList.remove("is-invalid"); clearFieldError(input);
      if (file && preview && window.URL) { preview.src = URL.createObjectURL(file); preview.classList.remove("d-none"); }
    });
  });

  /* Client-side form validation with animated feedback */
  document.querySelectorAll("form.needs-validation").forEach(function (form) {
    form.setAttribute("novalidate", "novalidate");
    function checkCustom(field) {
      if (field.hasAttribute("data-isbn")) {
        field.setCustomValidity(field.value && !validIsbn(field.value) ? "Not a valid ISBN-10 or ISBN-13 (check digit failed)." : "");
      }
      if (field.hasAttribute("data-match")) {
        var other = document.getElementById(field.getAttribute("data-match"));
        field.setCustomValidity(other && field.value !== other.value ? "Passwords do not match." : "");
      }
    }
    function validateField(field) {
      if (field.type === "file") { return; }
      checkCustom(field);
      var ok = field.checkValidity();
      field.classList.toggle("is-invalid", !ok);
      field.classList.toggle("is-valid", ok && field.value !== "");
      if (!ok) { showFieldError(field, field.validationMessage); } else { clearFieldError(field); }
    }
    form.querySelectorAll("input, select, textarea").forEach(function (field) {
      field.addEventListener("blur", function () { if (field.value !== "" || field.classList.contains("is-invalid")) { validateField(field); } });
      field.addEventListener("input", function () { if (field.classList.contains("is-invalid")) { validateField(field); } });
    });
    form.addEventListener("submit", function (event) {
      var firstBad = null;
      form.querySelectorAll("input, select, textarea").forEach(function (field) {
        validateField(field);
        if (field.type === "file" && !field.checkValidity()) { field.classList.add("is-invalid"); }
        if (!field.checkValidity() && !firstBad) { firstBad = field; }
      });
      if (firstBad) { event.preventDefault(); firstBad.focus(); return; }
      var btn = form.querySelector("button[type=submit]");
      if (btn && !btn.classList.contains("is-loading")) {
        btn.classList.add("is-loading");
        btn.insertAdjacentHTML("afterbegin", '<span class="spinner-border me-2" aria-hidden="true"></span>');
      }
    });
  });
})();
