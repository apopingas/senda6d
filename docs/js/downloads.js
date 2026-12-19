/* Senda6D — Descargas desde GitHub Releases API (doble descarga .ipa + add-on + SHA-256) */
(function () {
  const cfg = window.SENDA_CONFIG;
  if (!cfg) return;

  const btnBoth = document.getElementById("btn-download-both");
  const linkIpa = document.getElementById("link-only-ipa");
  const linkAddon = document.getElementById("link-only-addon");
  const tray = document.getElementById("download-tray");
  const trayTitle = document.getElementById("download-tray-title");
  const trayList = document.getElementById("download-tray-list");
  const trayClose = document.getElementById("download-tray-close");
  const versionBadge = document.getElementById("hero-version");

  let releaseCache = null;

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }

  function triggerDownload(url, filename) {
    const a = document.createElement("a");
    a.href = url;
    if (filename) a.download = filename;
    a.rel = "noopener";
    a.style.display = "none";
    document.body.appendChild(a);
    a.click();
    setTimeout(() => a.remove(), 250);
  }

  async function fetchRelease() {
    if (releaseCache) return releaseCache;
    try {
      const res = await fetch(cfg.releasesApiUrl, {
        headers: { Accept: "application/vnd.github+json" }
      });
      if (!res.ok) return null;
      const data = await res.json();
      const assets = Array.isArray(data.assets) ? data.assets : [];

      let checksums = {};
      const sumAsset = assets.find((a) => /sha256/i.test(a.name));
      if (sumAsset && sumAsset.browser_download_url) {
        try {
          const sumRes = await fetch(sumAsset.browser_download_url);
          if (sumRes.ok) {
            const text = await sumRes.text();
            text.split(/\r?\n/).forEach((line) => {
              const m = line.trim().match(/^([a-fA-F0-9]{64})\s+\*?(.+)$/);
              if (m) checksums[m[2].trim()] = m[1].toLowerCase();
            });
          }
        } catch (_) {
          // CORS on GitHub release assets may skip client-side fetch; keep direct link available
        }
      }

      releaseCache = {
        tag: data.tag_name || `v${cfg.version}`,
        htmlUrl: data.html_url || cfg.releasesLatestUrl,
        bundle: assets.find((a) => /-bundle\.zip$/i.test(a.name)) || null,
        ipa: assets.find((a) => /\.ipa$/i.test(a.name)) || null,
        addon: assets.find((a) => /addon.*\.zip$/i.test(a.name)) || null,
        checksumAsset: sumAsset || null,
        checksums
      };
      return releaseCache;
    } catch (_) {
      return null;
    }
  }

  function renderTray(rel) {
    if (!tray || !trayList) return;
    if (trayTitle) {
      trayTitle.textContent = rel ? `Release ${rel.tag}` : "Descargas";
    }
    trayList.innerHTML = "";

    const items = rel
      ? [rel.bundle, rel.ipa, rel.addon, rel.checksumAsset].filter(Boolean)
      : [];

    if (items.length === 0) {
      const row = document.createElement("div");
      row.className = "asset-row";
      row.innerHTML =
        `<span class="asset-name">GitHub Releases</span>` +
        `<a class="mini-btn" href="${cfg.releasesLatestUrl}" target="_blank" rel="noopener">Abrir</a>`;
      trayList.appendChild(row);
    } else {
      items.forEach((asset) => {
        const hash = rel.checksums && rel.checksums[asset.name];
        const row = document.createElement("div");
        row.className = "asset-row";

        const meta = document.createElement("div");
        meta.className = "asset-meta";
        const nameEl = document.createElement("span");
        nameEl.className = "asset-name";
        nameEl.textContent = asset.name;
        const sizeEl = document.createElement("span");
        sizeEl.className = "asset-size";
        sizeEl.textContent = formatBytes(asset.size);
        meta.appendChild(nameEl);
        if (sizeEl.textContent) meta.appendChild(sizeEl);

        const actions = document.createElement("div");
        actions.className = "asset-actions";

        if (hash) {
          const copyBtn = document.createElement("button");
          copyBtn.type = "button";
          copyBtn.className = "mini-btn";
          copyBtn.textContent = "SHA-256";
          copyBtn.title = hash;
          copyBtn.addEventListener("click", async () => {
            try {
              await navigator.clipboard.writeText(hash);
              copyBtn.textContent = "Copiado";
              setTimeout(() => (copyBtn.textContent = "SHA-256"), 1400);
            } catch (_) {
              window.prompt("SHA-256:", hash);
            }
          });
          actions.appendChild(copyBtn);
        }

        const dl = document.createElement("a");
        dl.className = "mini-btn";
        dl.href = asset.browser_download_url;
        dl.rel = "noopener";
        dl.textContent = "Descargar";
        actions.appendChild(dl);

        row.appendChild(meta);
        row.appendChild(actions);
        trayList.appendChild(row);
      });
    }

    tray.classList.add("is-open");
  }

  if (trayClose && tray) {
    trayClose.addEventListener("click", () => tray.classList.remove("is-open"));
  }

  // Pre-load latest release metadata for version badge & single-file links
  fetchRelease().then((rel) => {
    if (!rel) return;
    if (versionBadge) versionBadge.textContent = rel.tag;
    if (linkIpa && rel.ipa) linkIpa.href = rel.ipa.browser_download_url;
    if (linkAddon && rel.addon) linkAddon.href = rel.addon.browser_download_url;
  });

  if (btnBoth) {
    btnBoth.addEventListener("click", async () => {
      const rel = await fetchRelease();
      if (!rel) {
        window.open(cfg.releasesLatestUrl, "_blank", "noopener");
        return;
      }
      if (rel.bundle) {
        triggerDownload(rel.bundle.browser_download_url, rel.bundle.name);
        renderTray(rel);
        return;
      }
      if (rel.ipa) {
        triggerDownload(rel.ipa.browser_download_url, rel.ipa.name);
      }
      if (rel.addon) {
        setTimeout(() => {
          triggerDownload(rel.addon.browser_download_url, rel.addon.name);
        }, 600);
      }
      renderTray(rel);
    });
  }
})();
