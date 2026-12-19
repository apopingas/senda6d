/* Senda6D — Lectura REAL de docs/data/donations.json y estado de campaña Vaki */
(function () {
  const cfg = window.SENDA_CONFIG;
  if (!cfg) return;

  const usdFmt = (n) => `$${(Number(n) || 0).toFixed(2)}`;
  const copFmt = (n) => {
    try {
      return `${new Intl.NumberFormat("es-CO", { maximumFractionDigits: 0 }).format(n)} COP`;
    } catch (_) {
      return `${Math.round(n)} COP`;
    }
  };

  function setupVakiButton(btn) {
    if (!btn) return;
    const url = (cfg.ENLACE_VAKI || "").trim();
    const lang = (window.SENDA_I18N && window.SENDA_I18N.getLang()) || "es";
    if (url) {
      btn.href = url;
      btn.target = "_blank";
      btn.rel = "noopener";
      btn.removeAttribute("aria-disabled");
      btn.classList.remove("btn-disabled");
      btn.classList.add("btn-primary");
      btn.textContent = lang === "en" ? "Support on Vaki" : "Apoyar en Vaki";
    } else {
      btn.removeAttribute("href");
      btn.setAttribute("aria-disabled", "true");
      btn.classList.remove("btn-primary");
      btn.classList.add("btn-disabled");
      btn.textContent = lang === "en" ? "Vaki campaign coming soon" : "Campaña en Vaki próximamente";
    }
  }

  function renderLedger(data) {
    const goal = Number(data.goal_net_usd || cfg.goalUsd || 100);
    const totalNet = Number(data.total_net_usd || 0);
    const totalGross = Number(data.total_gross_usd || 0);
    const donations = Array.isArray(data.donations) ? data.donations : [];
    const expenses = Array.isArray(data.expenses) ? data.expenses : [];
    const count = Number.isFinite(Number(data.count)) ? Number(data.count) : donations.length;
    const pct = goal > 0 ? Math.min(100, Math.max(0, (totalNet / goal) * 100)) : 0;

    // Index progress card
    const amountEl = document.getElementById("vaki-amount");
    const pctEl = document.getElementById("vaki-pct");
    const barEl = document.getElementById("vaki-bar");
    const metaEl = document.getElementById("vaki-meta");

    if (amountEl) {
      amountEl.innerHTML = `${usdFmt(totalNet)} <small>/ ${usdFmt(goal)} USD</small>`;
    }
    if (pctEl) {
      pctEl.textContent = `${pct.toFixed(1)}%`;
    }
    if (barEl) {
      const setWidth = () => {
        barEl.style.width = `${pct}%`;
      };
      if ("IntersectionObserver" in window) {
        const io = new IntersectionObserver(
          (entries) => {
            entries.forEach((e) => {
              if (e.isIntersecting) {
                requestAnimationFrame(setWidth);
                io.unobserve(e.target);
              }
            });
          },
          { threshold: 0.2 }
        );
        io.observe(barEl);
      } else {
        setWidth();
      }
    }
    if (metaEl) {
      const updated = data.last_updated ? ` · Act. ${data.last_updated}` : "";
      metaEl.textContent = `${usdFmt(totalNet)} / ${usdFmt(goal)} USD · ${count} aportes registrados${updated}`;
    }

    // Transparency page KPIs
    const kpiNet = document.getElementById("kpi-net");
    const kpiGross = document.getElementById("kpi-gross");
    const kpiCount = document.getElementById("kpi-count");
    const kpiUpdated = document.getElementById("kpi-updated");

    if (kpiNet) kpiNet.textContent = `${usdFmt(totalNet)} USD`;
    if (kpiGross) kpiGross.textContent = `${usdFmt(totalGross)} USD`;
    if (kpiCount) kpiCount.textContent = String(count);
    if (kpiUpdated) kpiUpdated.textContent = data.last_updated || "Sin aportes";

    // Donations table
    const donBody = document.getElementById("donations-tbody");
    if (donBody) {
      donBody.innerHTML = "";
      if (donations.length === 0) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="6" class="empty-state">Aún no hay aportes registrados. El saldo verificado es $0.00 / $100.00 USD.</td>`;
        donBody.appendChild(tr);
      } else {
        donations
          .slice()
          .reverse()
          .forEach((d) => {
            const tr = document.createElement("tr");
            const grossText =
              d.currency === "COP"
                ? copFmt(d.gross_amount)
                : `${usdFmt(d.gross_amount)} USD`;
            const cols = [
              d.date || "-",
              d.alias || "Anónimo",
              d.platform || "Vaki",
              grossText,
              `${usdFmt(d.net_usd)} USD`,
              d.note || "-"
            ];
            cols.forEach((val, i) => {
              const td = document.createElement("td");
              td.textContent = val;
              if (i === 0 || i === 3 || i === 4) td.className = "mono-cell";
              if (i === 5) td.className = "dim-cell";
              tr.appendChild(td);
            });
            donBody.appendChild(tr);
          });
      }
    }

    // Expenses table
    const expBody = document.getElementById("expenses-tbody");
    if (expBody) {
      expBody.innerHTML = "";
      if (expenses.length === 0) {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td colspan="4" class="empty-state">Sin gastos aún. El recibo del Apple Developer Program se publicará aquí al llegar a $100.00 USD netos.</td>`;
        expBody.appendChild(tr);
      } else {
        expenses.forEach((ex) => {
          const tr = document.createElement("tr");
          [ex.date || "-", ex.item || "-", `${usdFmt(ex.amount_usd)} USD`, ex.receipt_url || "-"].forEach((val, i) => {
            const td = document.createElement("td");
            if (i === 3 && /^https?:\/\//.test(val)) {
              const a = document.createElement("a");
              a.className = "text-link";
              a.href = val;
              a.target = "_blank";
              a.rel = "noopener";
              a.textContent = "Ver comprobante";
              td.appendChild(a);
            } else {
              td.textContent = val;
            }
            if (i === 0 || i === 2) td.className = "mono-cell";
            tr.appendChild(td);
          });
          expBody.appendChild(tr);
        });
      }
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const vakiBtns = document.querySelectorAll("[data-vaki-btn]");
    vakiBtns.forEach(setupVakiButton);
    window.addEventListener("senda:lang", () => vakiBtns.forEach(setupVakiButton));

    const histLink = document.getElementById("ledger-history-link");
    if (histLink) histLink.href = cfg.ledgerHistoryUrl;

    const vakiCampLink = document.getElementById("vaki-campaign-link");
    if (vakiCampLink) {
      if ((cfg.ENLACE_VAKI || "").trim()) {
        vakiCampLink.href = cfg.ENLACE_VAKI.trim();
        vakiCampLink.style.display = "inline-flex";
      } else {
        vakiCampLink.style.display = "none";
      }
    }

    fetch(cfg.ledgerUrl, { cache: "no-store" })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data) renderLedger(data);
      })
      .catch(() => {
        renderLedger({
          goal_net_usd: cfg.goalUsd,
          total_net_usd: 0,
          total_gross_usd: 0,
          count: 0,
          last_updated: null,
          donations: [],
          expenses: []
        });
      });
  });
})();
