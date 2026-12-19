/* Senda6D — Selector discreto ES / EN */
(function () {
  const DICT = {
    es: {
      "nav.how": "Cómo funciona",
      "nav.downloads": "Descargas",
      "nav.security": "Seguridad",
      "nav.support": "Apoyar",
      "nav.repo": "GitHub",
      "hero.eyebrow": "Cámara virtual 6DOF · iOS + Blender",
      "hero.title": "Tu iPhone como cámara en mano para Blender.",
      "hero.sub": "Rastreo 6DOF con ARKit puro y UDP local de 52 bytes. Sin suscripciones, sin streaming de video y pensado para mantener el teléfono frío.",
      "hero.btn_both": "Descargar app + add-on",
      "hero.btn_repo": "Ver repositorio",
      "hero.only_ipa": "Solo Senda6D.ipa",
      "hero.only_addon": "Solo add-on de Blender",
      "hero.tray_note": "Si el navegador bloquea la segunda descarga automática, usa los enlaces directos:",
      "how.index": "01 / Arquitectura",
      "how.title": "Tres piezas simples, 52 bytes por fotograma.",
      "how.lead": "Sin servidor intermedio ni codecs de video. El iPhone envía únicamente posición, rotación, flags y lente en formato binario Little-Endian.",
      "clutch.index": "02 / Mecánica y ejes",
      "clutch.title": "Camina sin teletransportar la cámara.",
      "clutch.lead": "Suelta Clutch para congelar la cámara virtual, retrocede en tu habitación y vuelve a pulsarlo para seguir avanzando desde el mismo punto.",
      "clutch.btn_hold": "Mantén Clutch",
      "clutch.btn_engaged": "Clutch activo",
      "clutch.btn_toggle_hint": "Mantén pulsado (o doble clic para fijar)",
      "clutch.slider": "Posición física en la habitación",
      "clutch.reset": "Reiniciar",
      "thermal.index": "03 / Hoja térmica",
      "thermal.title": "Lo que decidimos no meter.",
      "thermal.lead": "No transmitir el viewport de Blender al iPhone ni usar ARView o RealityKit es una decisión técnica: menos calor, más batería y latencia por debajo de 3 ms en Wi-Fi local.",
      "sec.index": "04 / Privacidad",
      "sec.title": "Red local, código abierto y cero video guardado.",
      "sec.item1_t": "Solo red local",
      "sec.item1_d": "Sin cuentas, sin login y sin servidores externos. Los paquetes van directo de tu iPhone a tu PC por UDP.",
      "sec.item2_t": "Código auditable",
      "sec.item2_d": "Los binarios se compilan en GitHub Actions desde este mismo repositorio con sumas SHA-256 verificables.",
      "sec.item3_t": "Sin video guardado",
      "sec.item3_d": "ARKit estima la pose en memoria dentro del teléfono. Ningún fotograma de cámara se graba ni sale del dispositivo.",
      "sec.link": "Ver informe completo de seguridad y permisos",
      "vaki.index": "05 / Apoyo voluntario",
      "vaki.title": "Publicar Senda6D firmada y gratis en la App Store.",
      "vaki.lead": "La meta anual del Apple Developer Program cuesta $100 USD. Recaudamos vía Vaki (acepta PSE, Nequi en Colombia y tarjetas internacionales) para evitar que los usuarios tengan que renovar el archivo cada 7 días.",
      "vaki.btn_soon": "Campaña en Vaki próximamente",
      "vaki.btn_go": "Apoyar en Vaki",
      "vaki.disclosure": "Todo lo recaudado hasta llegar a $100 USD se destina exclusivamente a pagar la publicación de la app firmada y gratis para todos. Si se supera esa meta, el excedente se usa como apoyo directo al creador para agradecer y seguir manteniendo el proyecto.",
      "vaki.policy_link": "Ver política completa, registro real y seguridad",
      "footer.license": "Licencia MIT",
      "footer.privacy": "Privacidad",
      "footer.transparency": "Transparencia",
      "footer.security": "Seguridad",
      "tr.eyebrow": "Seguridad, privacidad y fondos",
      "tr.title": "Transparencia verificable.",
      "tr.lead": "Documentación clara de qué permisos usa Senda6D, qué no hace la app y cómo se registra cada aporte real en Vaki."
    },
    en: {
      "nav.how": "How it works",
      "nav.downloads": "Downloads",
      "nav.security": "Security",
      "nav.support": "Support",
      "nav.repo": "GitHub",
      "hero.eyebrow": "6DOF Virtual Camera · iOS + Blender",
      "hero.title": "Your iPhone as a handheld camera for Blender.",
      "hero.sub": "Pure ARKit 6DOF tracking over a 52-byte local UDP packet. No subscriptions, no video streaming, built to keep your iPhone cool.",
      "hero.btn_both": "Download app + add-on",
      "hero.btn_repo": "View repository",
      "hero.only_ipa": "Senda6D.ipa only",
      "hero.only_addon": "Blender add-on only",
      "hero.tray_note": "If your browser blocks the second automatic download, use the direct links:",
      "how.index": "01 / Architecture",
      "how.title": "Three simple parts, 52 bytes per frame.",
      "how.lead": "No relay server and no video codecs. The iPhone sends only position, rotation, flags, and lens focal length in Little-Endian binary format.",
      "clutch.index": "02 / Mechanics & axes",
      "clutch.title": "Walk forward without teleporting the camera.",
      "clutch.lead": "Release Clutch to freeze the virtual camera, step back in your room, and press again to continue from the exact same spot.",
      "clutch.btn_hold": "Hold Clutch",
      "clutch.btn_engaged": "Clutch active",
      "clutch.btn_toggle_hint": "Press and hold (or double-click to latch)",
      "clutch.slider": "Physical position in room",
      "clutch.reset": "Reset",
      "thermal.index": "03 / Thermal sheet",
      "thermal.title": "What we chose to leave out.",
      "thermal.lead": "Skipping Blender viewport streaming to the phone and skipping ARView/RealityKit is deliberate: lower heat, longer battery life, and sub-3 ms LAN latency.",
      "sec.index": "04 / Privacy",
      "sec.title": "Local network, open source, zero saved video.",
      "sec.item1_t": "Local network only",
      "sec.item1_d": "No accounts, no login, no external servers. Packets go straight from your iPhone to your PC over UDP.",
      "sec.item2_t": "Auditable code",
      "sec.item2_d": "Binaries are built in GitHub Actions from this exact repository with verifiable SHA-256 checksums.",
      "sec.item3_t": "Zero stored video",
      "sec.item3_d": "ARKit computes pose in memory on device. No camera frame is ever recorded or sent over Wi-Fi.",
      "sec.link": "Read the full security and permissions report",
      "vaki.index": "05 / Voluntary support",
      "vaki.title": "Ship Senda6D signed and free on the App Store.",
      "vaki.lead": "The annual Apple Developer Program fee is $100 USD. We raise it via Vaki (supports local Colombian payments like PSE/Nequi and international cards) so users no longer need 7-day sideload renewals.",
      "vaki.btn_soon": "Vaki campaign coming soon",
      "vaki.btn_go": "Support on Vaki",
      "vaki.disclosure": "All funds up to $100 USD go exclusively toward paying for the signed, free App Store release for everyone. Any surplus supports the creator directly as thanks and to keep maintaining the project.",
      "vaki.policy_link": "See full policy, live ledger, and security",
      "footer.license": "MIT License",
      "footer.privacy": "Privacy",
      "footer.transparency": "Transparency",
      "footer.security": "Security",
      "tr.eyebrow": "Security, privacy, and funds",
      "tr.title": "Verifiable transparency.",
      "tr.lead": "Clear documentation of what permissions Senda6D uses, what it never does, and how every real Vaki contribution is recorded."
    }
  };

  function getLang() {
    try {
      const saved = localStorage.getItem("senda6d_lang");
      if (saved === "es" || saved === "en") return saved;
    } catch (_) {}
    return (window.SENDA_CONFIG && window.SENDA_CONFIG.defaultLang) || "es";
  }

  function applyLang(lang) {
    const table = DICT[lang] || DICT.es;
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (table[key]) {
        el.textContent = table[key];
      }
    });
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.getAttribute("data-lang-btn") === lang);
      btn.setAttribute("aria-pressed", btn.getAttribute("data-lang-btn") === lang ? "true" : "false");
    });
    try {
      localStorage.setItem("senda6d_lang", lang);
    } catch (_) {}
    window.dispatchEvent(new CustomEvent("senda:lang", { detail: { lang } }));
  }

  window.SENDA_I18N = { getLang, applyLang };

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        applyLang(btn.getAttribute("data-lang-btn"));
      });
    });
    applyLang(getLang());
  });
})();
