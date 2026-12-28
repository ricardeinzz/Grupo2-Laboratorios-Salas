(function () {
  const root = document.documentElement;
  const THEME_KEY = "fis_theme_v2";
  const FONT_KEY = "fis_font_scale";
  const RAIL_KEY = "fis_rail_collapsed";

  const savedTheme = localStorage.getItem(THEME_KEY) || "light";
  root.setAttribute("data-theme", savedTheme);

  let fontScale = parseFloat(localStorage.getItem(FONT_KEY) || "1");
  if (Number.isNaN(fontScale) || fontScale < 0.88 || fontScale > 1.2) {
    fontScale = 1;
  }
  root.style.setProperty("--font-scale", String(fontScale));

  function updateThemeButton() {
    const btn = document.getElementById("themeToggleBtn");
    if (!btn) return;
    const isDark = root.getAttribute("data-theme") === "dark";
    btn.setAttribute("aria-pressed", String(isDark));
    btn.setAttribute(
      "title",
      isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"
    );
    btn.setAttribute(
      "aria-label",
      isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro"
    );
  }

  document.addEventListener("DOMContentLoaded", () => {
    updateThemeButton();

    const themeBtn = document.getElementById("themeToggleBtn");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", next);
        localStorage.setItem(THEME_KEY, next);
        updateThemeButton();
      });
    }

    const incBtn = document.getElementById("fontIncBtn");
    const decBtn = document.getElementById("fontDecBtn");
    if (incBtn) {
      incBtn.addEventListener("click", () => {
        fontScale = Math.min(1.2, Math.round((fontScale + 0.08) * 100) / 100);
        root.style.setProperty("--font-scale", String(fontScale));
        localStorage.setItem(FONT_KEY, String(fontScale));
      });
    }
    if (decBtn) {
      decBtn.addEventListener("click", () => {
        fontScale = Math.max(0.88, Math.round((fontScale - 0.08) * 100) / 100);
        root.style.setProperty("--font-scale", String(fontScale));
        localStorage.setItem(FONT_KEY, String(fontScale));
      });
    }

    const headerBar = document.getElementById("headerBar");
    const utilityBar = document.querySelector(".utility-bar");
    if (headerBar) {
      const syncHeaderScroll = () => {
        const utilH = utilityBar ? utilityBar.offsetHeight : 45;
        root.style.setProperty("--utility-h", `${utilH}px`);
        if (window.scrollY > 90) {
          headerBar.style.top = "";
          headerBar.classList.add("is-scrolled");
        } else {
          headerBar.classList.remove("is-scrolled");
          headerBar.style.top = `${Math.max(0, utilH - window.scrollY)}px`;
        }
      };
      window.addEventListener("scroll", syncHeaderScroll, { passive: true });
      window.addEventListener("resize", syncHeaderScroll, { passive: true });
      syncHeaderScroll();
    }

    const railWrap = document.getElementById("floatingRailWrap");
    const railToggle = document.getElementById("railToggleBtn");
    if (railWrap && railToggle) {
      if (localStorage.getItem(RAIL_KEY) === "1") {
        railWrap.classList.add("is-collapsed");
        railToggle.setAttribute("aria-expanded", "false");
      }
      railToggle.addEventListener("click", () => {
        const collapsed = railWrap.classList.toggle("is-collapsed");
        railToggle.setAttribute("aria-expanded", String(!collapsed));
        localStorage.setItem(RAIL_KEY, collapsed ? "1" : "0");
      });
    }

    function bindOverlay(openId, closeId, overlayId, focusInputId) {
      const openBtn = document.getElementById(openId);
      const closeBtn = document.getElementById(closeId);
      const overlay = document.getElementById(overlayId);
      if (!overlay) return;

      const openOverlay = () => {
        overlay.classList.add("open");
        document.body.style.overflow = "hidden";
        if (focusInputId) {
          const inp = document.getElementById(focusInputId);
          if (inp) setTimeout(() => inp.focus(), 60);
        }
      };
      const closeOverlay = () => {
        overlay.classList.remove("open");
        document.body.style.overflow = "";
      };

      if (openBtn) openBtn.addEventListener("click", openOverlay);
      if (closeBtn) closeBtn.addEventListener("click", closeOverlay);
      overlay.addEventListener("click", (e) => {
        if (e.target === overlay) closeOverlay();
      });
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && overlay.classList.contains("open")) {
          closeOverlay();
        }
      });
    }

    bindOverlay("menuOpenBtn", "menuCloseBtn", "glassDrawer");
    bindOverlay("searchOpenBtn", "searchCloseBtn", "searchModal", "modalSearchQ");

    const slides = Array.from(document.querySelectorAll(".hero-slide"));
    const dots = Array.from(document.querySelectorAll(".carousel-dot"));
    const playBtn = document.getElementById("heroCarouselToggle");
    if (slides.length > 1) {
      let current = 0;
      let playing = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      let timer = null;

      const showSlide = (index) => {
        current = (index + slides.length) % slides.length;
        slides.forEach((s, i) => s.classList.toggle("is-active", i === current));
        dots.forEach((d, i) => {
          d.classList.toggle("is-active", i === current);
          d.setAttribute("aria-selected", String(i === current));
        });
      };

      const renderPlayBtn = () => {
        if (!playBtn) return;
        playBtn.setAttribute("aria-label", playing ? "Pausar carrusel" : "Reanudar carrusel");
        playBtn.innerHTML = playing
          ? '<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>'
          : '<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><polygon points="6,4 20,12 6,20"/></svg>';
      };

      const startTimer = () => {
        if (timer) clearInterval(timer);
        if (!playing) return;
        timer = setInterval(() => showSlide(current + 1), 7500);
      };

      dots.forEach((dot, idx) => {
        dot.addEventListener("click", () => {
          showSlide(idx);
          startTimer();
        });
      });

      if (playBtn) {
        playBtn.addEventListener("click", () => {
          playing = !playing;
          renderPlayBtn();
          if (playing) {
            startTimer();
          } else if (timer) {
            clearInterval(timer);
          }
        });
      }

      renderPlayBtn();
      startTimer();
    }

    document.querySelectorAll("[data-set-input]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        const inputId = btn.dataset.setInput;
        const val = btn.dataset.setValue ?? "";
        const target = document.getElementById(inputId);
        if (!target) return;
        e.preventDefault();
        target.value = val;

        const group = btn.closest(".pill-group, .time-slot-grid");
        if (group) {
          group.querySelectorAll("[data-set-input]").forEach((sib) => {
            sib.classList.toggle("active", sib === btn);
          });
        }
        if (btn.dataset.autoSubmit === "1" && target.form) {
          target.form.submit();
        }
      });
    });

    const softCheck = document.getElementById("id_requiere_software");
    const softWrap = document.getElementById("softwareDetailWrap");
    const fechaInput = document.getElementById("id_fecha_reserva");
    if (softCheck && softWrap) {
      const syncSoft = () => {
        softWrap.style.display = softCheck.checked ? "block" : "none";
        if (fechaInput) {
          const minReg = fechaInput.dataset.minRegular;
          const minSoft = fechaInput.dataset.minSoftware;
          fechaInput.min = softCheck.checked ? minSoft : minReg;
          if (softCheck.checked && fechaInput.value && fechaInput.value < minSoft) {
            fechaInput.value = minSoft;
          }
        }
      };
      softCheck.addEventListener("change", syncSoft);
      syncSoft();
    }

    function bindSlotClicks(scope) {
      scope.querySelectorAll("[data-slot-start]").forEach((el) => {
        el.addEventListener("click", () => {
          const ini = document.getElementById("id_hora_inicio");
          const fin = document.getElementById("id_hora_fin");
          if (!ini || !fin) return;
          const start = el.dataset.slotStart;
          const [hh, mm] = start.split(":").map(Number);
          const endMins = Math.min(hh * 60 + mm + 120, 17 * 60);
          const eh = String(Math.floor(endMins / 60)).padStart(2, "0");
          const em = String(endMins % 60).padStart(2, "0");
          ini.value = start;
          fin.value = `${eh}:${em}`;
        });
      });
    }
    bindSlotClicks(document);

    const liveDate = document.getElementById("liveDateInput");
    const liveTrack = document.getElementById("liveDayBarTrack");
    const liveFree = document.getElementById("liveFreeSummary");
    if (liveDate && liveTrack) {
      liveDate.addEventListener("change", async () => {
        const codigo = liveDate.dataset.codigo;
        const fecha = liveDate.value;
        if (!codigo || !fecha) return;
        const formFecha = document.getElementById("id_fecha_reserva");
        if (formFecha) formFecha.value = fecha;
        try {
          const res = await fetch(
            `/api/disponibilidad/${encodeURIComponent(codigo)}/?fecha=${encodeURIComponent(fecha)}`
          );
          if (!res.ok) return;
          const data = await res.json();
          liveTrack.innerHTML = data.bloques_visuales
            .map(
              (b) =>
                `<div class="day-seg ${b.estado}" title="${b.detalle}" ${
                  b.estado === "libre" ? `data-slot-start="${b.inicio}"` : ""
                }></div>`
            )
            .join("");
          bindSlotClicks(liveTrack);
          if (liveFree) {
            if (!data.operativo) {
              liveFree.textContent =
                "Sin atención en la fecha seleccionada (solo lunes a viernes en espacios activos).";
            } else if (data.franjas_libres.length === 0) {
              liveFree.textContent = "No quedan franjas libres para esta fecha.";
            } else {
              liveFree.textContent =
                "Franjas libres: " +
                data.franjas_libres.map((f) => `${f.inicio}–${f.fin}`).join(" · ");
            }
          }
        } catch (_) {}
      });
    }
  });
})();
