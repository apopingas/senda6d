/* Senda6D — Configuración central del sitio (valores reales del repositorio) */
window.SENDA_CONFIG = Object.freeze({
  appName: "Senda6D",
  owner: "apopingas",
  repo: "senda6d",
  version: "1.1.0",
  bundleId: "com.apopingas.senda6d",
  blenderMin: "4.2.0",
  udpPort: 9000,
  discoveryPort: 9001,
  packetBytes: 52,
  packetStruct: "<4sBBHId3f4ff",
  repoUrl: "https://github.com/apopingas/senda6d",
  releasesLatestUrl: "https://github.com/apopingas/senda6d/releases/latest",
  releasesApiUrl: "https://api.github.com/repos/apopingas/senda6d/releases/latest",
  workflowsUrl: "https://github.com/apopingas/senda6d/actions",
  ledgerHistoryUrl: "https://github.com/apopingas/senda6d/commits/main/docs/data/donations.json",
  ledgerUrl: "./data/donations.json",
  defaultLang: "es",

  // ---------------------------------------------------------------------------
  // PEGA AQUÍ EL ENLACE DE TU CAMPAÑA EN VAKI (entre las comillas):
  ENLACE_VAKI: "",
  // ---------------------------------------------------------------------------

  goalUsd: 100.0,
  donationPlatform: "Vaki"
});
