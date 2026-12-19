/* Senda6D — Visor interactivo, inspector UDP (52 B) y demo interactiva de Clutch */
(function () {
  const prefersReducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Progressive reveal
  document.documentElement.classList.add("js-ready");
  const reveals = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && !prefersReducedMotion) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("is-visible"));
  }

  // Mobile nav toggle
  const menuBtn = document.getElementById("menu-toggle");
  const navWrap = document.getElementById("nav-wrap");
  if (menuBtn && navWrap) {
    menuBtn.addEventListener("click", () => {
      const open = navWrap.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    navWrap.querySelectorAll("a").forEach((a) => {
      a.addEventListener("click", () => {
        navWrap.classList.remove("is-open");
        menuBtn.setAttribute("aria-expanded", "false");
      });
    });
  }

  // 2. Hero Viewfinder Canvas (inertia tracking pointer/scroll)
  const vfCanvas = document.getElementById("vf-canvas");
  if (vfCanvas && vfCanvas.getContext) {
    const ctx = vfCanvas.getContext("2d");
    const ro = document.getElementById("vf-coords");
    const stage = vfCanvas.parentElement;

    let targetX = 0, targetY = 0, targetZ = 0;
    let curX = 0, curY = 0, curZ = 0;
    let w = 0, h = 0, dpr = 1;

    function resizeVF() {
      const rect = vfCanvas.getBoundingClientRect();
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = Math.max(1, rect.width);
      h = Math.max(1, rect.height);
      vfCanvas.width = Math.round(w * dpr);
      vfCanvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    resizeVF();
    window.addEventListener("resize", resizeVF);

    if (stage && !prefersReducedMotion) {
      stage.addEventListener("pointermove", (e) => {
        const rect = stage.getBoundingClientRect();
        targetX = ((e.clientX - rect.left) / rect.width - 0.5) * 1.4;
        targetY = ((e.clientY - rect.top) / rect.height - 0.5) * -0.9;
      });
      stage.addEventListener("pointerleave", () => {
        targetX = 0;
        targetY = 0;
      });
      window.addEventListener(
        "scroll",
        () => {
          const sy = Math.min(window.scrollY / 600, 1);
          targetZ = sy * -0.65;
        },
        { passive: true }
      );
    }

    // Minimalist wireframe room cube & subject box
    function project(x, y, z, cx, cy, scale) {
      const dist = 4.2 - curZ;
      const rx = x - curX * 0.9;
      const ry = y - curY * 0.7;
      const rz = z + dist;
      const f = scale / Math.max(0.8, rz);
      return [cx + rx * f, cy - ry * f];
    }

    function drawBox(halfW, halfH, halfD, ox, oy, oz, stroke, lineWidth) {
      const v = [
        [-halfW, -halfH, -halfD], [halfW, -halfH, -halfD],
        [halfW, halfH, -halfD],   [-halfW, halfH, -halfD],
        [-halfW, -halfH, halfD],  [halfW, -halfH, halfD],
        [halfW, halfH, halfD],    [-halfW, halfH, halfD]
      ].map(([x, y, z]) => project(x + ox, y + oy, z + oz, w / 2, h / 2, Math.min(w, h) * 1.55));
      const edges = [
        [0,1],[1,2],[2,3],[3,0],
        [4,5],[5,6],[6,7],[7,4],
        [0,4],[1,5],[2,6],[3,7]
      ];
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth;
      ctx.beginPath();
      edges.forEach(([a, b]) => {
        ctx.moveTo(v[a][0], v[a][1]);
        ctx.lineTo(v[b][0], v[b][1]);
      });
      ctx.stroke();
    }

    function renderVF() {
      curX += (targetX - curX) * 0.08;
      curY += (targetY - curY) * 0.08;
      curZ += (targetZ - curZ) * 0.08;

      ctx.clearRect(0, 0, w, h);

      // Subtle horizon grid lines
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.lineWidth = 1;
      for (let i = -3; i <= 3; i++) {
        const p1 = project(i * 0.65, -0.75, -2.0, w / 2, h / 2, Math.min(w, h) * 1.55);
        const p2 = project(i * 0.65, -0.75, 2.0, w / 2, h / 2, Math.min(w, h) * 1.55);
        ctx.beginPath();
        ctx.moveTo(p1[0], p1[1]);
        ctx.lineTo(p2[0], p2[1]);
        ctx.stroke();
      }
      for (let j = -2; j <= 2; j++) {
        const p1 = project(-1.95, -0.75, j * 0.8, w / 2, h / 2, Math.min(w, h) * 1.55);
        const p2 = project(1.95, -0.75, j * 0.8, w / 2, h / 2, Math.min(w, h) * 1.55);
        ctx.beginPath();
        ctx.moveTo(p1[0], p1[1]);
        ctx.lineTo(p2[0], p2[1]);
        ctx.stroke();
      }

      // Subject wireframe in center of 3D scene
      drawBox(0.55, 0.55, 0.55, 0, -0.1, 0, "rgba(237,237,235,0.42)", 1.15);
      drawBox(0.22, 0.22, 0.22, 0.9, -0.43, -0.5, "rgba(255,255,255,0.18)", 1);

      // Center crosshair
      const cx = w / 2;
      const cy = h / 2;
      ctx.strokeStyle = "rgba(237,237,235,0.5)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(cx - 10, cy);
      ctx.lineTo(cx - 3, cy);
      ctx.moveTo(cx + 3, cy);
      ctx.lineTo(cx + 10, cy);
      ctx.moveTo(cx, cy - 10);
      ctx.lineTo(cx, cy - 3);
      ctx.moveTo(cx, cy + 3);
      ctx.lineTo(cx, cy + 10);
      ctx.stroke();

      if (ro) {
        ro.textContent =
          `X ${curX >= 0 ? "+" : ""}${curX.toFixed(2)}m  ` +
          `Y ${(curZ * -1).toFixed(2)}m  ` +
          `Z ${(1.5 + curY).toFixed(2)}m`;
      }

      if (!prefersReducedMotion) {
        requestAnimationFrame(renderVF);
      }
    }

    renderVF();
  }

  // 3. Interactive 52-byte UDP Packet Inspector (exact match to blender_addon/protocol.py)
  const FIELDS = [
    {
      name: "magic",
      type: "4s (4 B)",
      offset: "0..3",
      es: "Firma fija b'BCAM'. Descarta cualquier datagrama ajeno que llegue al puerto UDP 9000.",
      en: "Fixed signature b'BCAM'. Drops any unrelated datagram arriving on UDP port 9000."
    },
    {
      name: "version",
      type: "uint8 (1 B)",
      offset: "4",
      es: "Versión del protocolo (1). Permite validar compatibilidad entre la app iOS y el add-on.",
      en: "Protocol version (1). Validates compatibility between the iOS app and Blender add-on."
    },
    {
      name: "flags",
      type: "uint8 (1 B)",
      offset: "5",
      es: "Bits de estado: 0x01 = REC · 0x02 = Clutch · 0x04 = Recenter · 0x08 = Play/Pause.",
      en: "Status bitfield: 0x01 = REC · 0x02 = Clutch · 0x04 = Recenter · 0x08 = Play/Pause."
    },
    {
      name: "reserved",
      type: "uint16 (2 B)",
      offset: "6..7",
      es: "Relleno de alineación en 0 para mantener el paquete en exactamente 52 bytes alineados.",
      en: "Zero-filled alignment padding to keep the packet aligned at exactly 52 bytes."
    },
    {
      name: "seq",
      type: "uint32 (4 B)",
      offset: "8..11",
      es: "Número de secuencia incremental. El add-on descarta paquetes duplicados o atrasados.",
      en: "Incremental sequence number. The add-on discards duplicate or out-of-order packets."
    },
    {
      name: "timestamp",
      type: "float64 (8 B)",
      offset: "12..19",
      es: "Tiempo monotónico en segundos proveniente de ARFrame.timestamp.",
      en: "Monotonic timestamp in seconds sourced from ARFrame.timestamp."
    },
    {
      name: "px, py, pz",
      type: "3 × float32 (12 B)",
      offset: "20..31",
      es: "Posición mundial del iPhone en metros dentro del sistema ARKit (Y-up).",
      en: "iPhone world position in meters in the ARKit (Y-up) coordinate system."
    },
    {
      name: "qx,qy,qz,qw",
      type: "4 × float32 (16 B)",
      offset: "32..47",
      es: "Rotación como cuaternión (x, y, z, w) en ARKit. En Blender se transforma a Z-up.",
      en: "Rotation quaternion (x, y, z, w) in ARKit. Converted to Z-up inside Blender."
    },
    {
      name: "focal_mm",
      type: "float32 (4 B)",
      offset: "48..51",
      es: "Distancia focal en mm (24 / 35 / 50 / 85). Enviar 0.0 deja intacto el lente de Blender.",
      en: "Focal length in mm (24 / 35 / 50 / 85). Sending 0.0 leaves Blender's lens unchanged."
    }
  ];

  const strip = document.getElementById("packet-strip");
  const detailMeta = document.getElementById("packet-detail-meta");
  const detailDesc = document.getElementById("packet-detail-desc");
  let activeFieldIdx = 0;

  function renderPacketDetail(idx) {
    activeFieldIdx = idx;
    const f = FIELDS[idx];
    const lang = (window.SENDA_I18N && window.SENDA_I18N.getLang()) || "es";
    if (detailMeta) {
      detailMeta.textContent = `${f.name} · ${f.type} · offset ${f.offset}`;
    }
    if (detailDesc) {
      detailDesc.textContent = lang === "en" ? f.en : f.es;
    }
    if (strip) {
      strip.querySelectorAll(".packet-field").forEach((el, i) => {
        el.classList.toggle("is-active", i === idx);
        el.setAttribute("aria-selected", i === idx ? "true" : "false");
      });
    }
  }

  if (strip) {
    FIELDS.forEach((f, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "packet-field";
      btn.setAttribute("role", "tab");
      btn.innerHTML =
        `<span class="packet-field-name">${f.name}</span>` +
        `<span class="packet-field-bytes">${f.type.replace(/.*\(|\)/g, "")}</span>`;
      btn.addEventListener("click", () => renderPacketDetail(idx));
      btn.addEventListener("mouseenter", () => renderPacketDetail(idx));
      strip.appendChild(btn);
    });
    renderPacketDetail(0);
    window.addEventListener("senda:lang", () => renderPacketDetail(activeFieldIdx));
  }

  // 4. Interactive Clutch Room Simulation
  const clutchCanvas = document.getElementById("clutch-canvas");
  const clutchBtn = document.getElementById("clutch-btn");
  const roomSlider = document.getElementById("room-slider");
  const clutchReset = document.getElementById("clutch-reset");
  const outPhone = document.getElementById("out-phone");
  const outCam = document.getElementById("out-cam");
  const outState = document.getElementById("out-state");

  if (clutchCanvas && clutchCanvas.getContext && clutchBtn && roomSlider) {
    const cctx = clutchCanvas.getContext("2d");
    let cw = 0, ch = 0;

    let clutchHeld = false;
    let clutchLatched = false;
    let phonePos = 0.0; // meters [0..3]
    let phoneAnchor = 0.0;
    let camAnchor = 0.0;
    let camPos = 0.0; // virtual camera meters (can go beyond 3 m!)

    function isEngaged() {
      return clutchHeld || clutchLatched;
    }

    function updateClutchVisuals() {
      const active = isEngaged();
      const lang = (window.SENDA_I18N && window.SENDA_I18N.getLang()) || "es";
      clutchBtn.classList.toggle("is-engaged", active);
      clutchBtn.textContent = active
        ? (lang === "en" ? "Clutch active" : "Clutch activo")
        : (lang === "en" ? "Hold Clutch" : "Mantén Clutch");
      if (outState) {
        outState.textContent = active
          ? (lang === "en" ? "TRACKING" : "SIGUIENDO")
          : (lang === "en" ? "FROZEN" : "CONGELADA");
      }
    }

    function engage() {
      phoneAnchor = phonePos;
      camAnchor = camPos;
      updateClutchVisuals();
    }

    function resizeClutch() {
      const rect = clutchCanvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      cw = Math.max(1, rect.width);
      ch = Math.max(1, rect.height);
      clutchCanvas.width = Math.round(cw * dpr);
      clutchCanvas.height = Math.round(ch * dpr);
      cctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      drawClutch();
    }

    function drawClutch() {
      cctx.clearRect(0, 0, cw, ch);

      const padX = 28;
      const trackW = Math.max(60, cw - padX * 2);

      // Top lane: physical room (0..3m)
      const yRoom = ch * 0.34;
      cctx.strokeStyle = "rgba(255,255,255,0.12)";
      cctx.lineWidth = 1;
      cctx.beginPath();
      cctx.moveTo(padX, yRoom);
      cctx.lineTo(padX + trackW, yRoom);
      cctx.stroke();

      for (let m = 0; m <= 3; m++) {
        const x = padX + (m / 3) * trackW;
        cctx.beginPath();
        cctx.moveTo(x, yRoom - 5);
        cctx.lineTo(x, yRoom + 5);
        cctx.stroke();
      }

      const px = padX + (phonePos / 3) * trackW;
      cctx.fillStyle = "#8b8b92";
      cctx.font = "10px 'IBM Plex Mono', monospace";
      cctx.fillText("HABITACION REAL (0-3m)", padX, yRoom - 16);
      cctx.fillStyle = isEngaged() ? "#ededeb" : "#8b8b92";
      cctx.fillRect(px - 7, yRoom - 9, 14, 18);

      // Bottom lane: Blender virtual scene (0..9m)
      const yScene = ch * 0.74;
      cctx.strokeStyle = "rgba(255,255,255,0.12)";
      cctx.beginPath();
      cctx.moveTo(padX, yScene);
      cctx.lineTo(padX + trackW, yScene);
      cctx.stroke();

      for (let m = 0; m <= 9; m += 3) {
        const x = padX + (m / 9) * trackW;
        cctx.beginPath();
        cctx.moveTo(x, yScene - 5);
        cctx.lineTo(x, yScene + 5);
        cctx.stroke();
      }

      const clampedCam = Math.max(0, Math.min(9, camPos));
      const cx = padX + (clampedCam / 9) * trackW;
      cctx.fillStyle = "#8b8b92";
      cctx.fillText("ESCENA BLENDER (0-9m)", padX, yScene - 16);

      // Anchor tick
      const ax = padX + (Math.max(0, Math.min(9, camAnchor)) / 9) * trackW;
      cctx.strokeStyle = "rgba(255,255,255,0.35)";
      cctx.setLineDash([3, 3]);
      cctx.beginPath();
      cctx.moveTo(ax, yScene - 11);
      cctx.lineTo(ax, yScene + 11);
      cctx.stroke();
      cctx.setLineDash([]);

      // Virtual camera triangle
      cctx.fillStyle = isEngaged() ? "#ededeb" : "#63636a";
      cctx.beginPath();
      cctx.moveTo(cx + 10, yScene);
      cctx.lineTo(cx - 7, yScene - 8);
      cctx.lineTo(cx - 7, yScene + 8);
      cctx.closePath();
      cctx.fill();

      // Connection line when engaged
      if (isEngaged()) {
        cctx.strokeStyle = "rgba(237,237,235,0.22)";
        cctx.setLineDash([2, 3]);
        cctx.beginPath();
        cctx.moveTo(px, yRoom + 10);
        cctx.lineTo(cx, yScene - 10);
        cctx.stroke();
        cctx.setLineDash([]);
      }

      if (outPhone) outPhone.textContent = `${phonePos.toFixed(2)} m`;
      if (outCam) outCam.textContent = `${camPos.toFixed(2)} m`;
    }

    roomSlider.addEventListener("input", () => {
      phonePos = parseFloat(roomSlider.value) || 0;
      if (isEngaged()) {
        camPos = Math.max(0, Math.min(9, camAnchor + (phonePos - phoneAnchor)));
      }
      drawClutch();
    });

    clutchBtn.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      clutchHeld = true;
      engage();
      drawClutch();
    });
    window.addEventListener("pointerup", () => {
      if (clutchHeld) {
        clutchHeld = false;
        if (!isEngaged()) {
          camAnchor = camPos;
        }
        updateClutchVisuals();
        drawClutch();
      }
    });
    clutchBtn.addEventListener("dblclick", () => {
      clutchLatched = !clutchLatched;
      if (clutchLatched) {
        engage();
      } else {
        camAnchor = camPos;
      }
      updateClutchVisuals();
      drawClutch();
    });
    clutchBtn.addEventListener("keydown", (e) => {
      if (e.code === "Space" || e.code === "Enter") {
        e.preventDefault();
        clutchLatched = !clutchLatched;
        if (clutchLatched) engage();
        updateClutchVisuals();
        drawClutch();
      }
    });

    if (clutchReset) {
      clutchReset.addEventListener("click", () => {
        clutchHeld = false;
        clutchLatched = false;
        phonePos = 0;
        phoneAnchor = 0;
        camAnchor = 0;
        camPos = 0;
        roomSlider.value = "0";
        updateClutchVisuals();
        drawClutch();
      });
    }

    window.addEventListener("resize", resizeClutch);
    window.addEventListener("senda:lang", updateClutchVisuals);
    updateClutchVisuals();
    resizeClutch();
  }
})();
