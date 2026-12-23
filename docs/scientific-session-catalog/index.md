---
description: "Catalogo delle sessioni scientifiche Digital StarGate: ricerca e filtri, metriche osservative, documentazione e provenienza versionata."
---

<link rel="stylesheet" href="../styles/scientific-session-explorer.css">

<div class="dsg-session-explorer" data-session-catalog="../data/scientific-session-catalog.json">

<section class="dsg-session-hero">
<!-- DSG:IMMERSIVE-SCENE -->
  <span class="dsg-session-kicker">DIGITAL STARGATE · SCIENTIFIC SESSION CATALOG</span>
  <h1>Esplora le sessioni scientifiche</h1>
  <p>
    Catalogo navigabile costruito sui dataset versionati del repository. Le schede presentano
    una vista sintetica; metriche sorgente, documentazione ed evidenze restano autorevoli.
  </p>
  <div class="dsg-session-hero__actions">
    <a href="../scientific-platform/">Scientific Platform</a>
    <a href="../scientific-platform-intelligence/">Scientific Intelligence</a>
    <a href="../architecture/validation/AP-013-Session-Discovery-Execution-Evidence/">Discovery Evidence</a>
  </div>
</section>

<section class="dsg-session-kpis" data-session-kpis aria-live="polite">
  <article><span>SESSIONI CON LIGHT</span><strong>—</strong><small data-session-acquisition-count>acquisizioni scientifiche</small></article>
  <article><span>TARGET</span><strong>—</strong><small>oggetti identificati distinti</small></article>
  <article><span>INTEGRAZIONE</span><strong>—</strong><small>ore complessive</small></article>
  <article><span>QUALITÀ</span><strong>—</strong><small>sessioni validate</small></article>
</section>

<section class="dsg-session-toolbar" aria-label="Filtri catalogo">
  <label>
    <span>Ricerca</span>
    <input type="search" placeholder="Sessione, target, telescopio, camera…" data-session-search>
  </label>
  <label>
    <span>Anno</span>
    <select data-session-year><option value="">Tutti</option></select>
  </label>
  <label>
    <span>Target</span>
    <select data-session-target><option value="">Tutti</option></select>
  </label>
  <label>
    <span>Qualità</span>
    <select data-session-quality>
      <option value="">Tutte</option>
      <option value="VALIDATED_ANALYTICS">Validated</option>
      <option value="ATTENTION_REQUIRED">Attention required</option>
      <option value="METADATA_INCOMPLETE">Metadata incompleti</option>
    </select>
  </label>
  <label class="dsg-session-technical-toggle">
    <input type="checkbox" data-session-technical>
    <span>Mostra pacchetti tecnici</span>
  </label>
  <button type="button" data-session-reset>Reimposta</button>
  <button type="button" data-session-refresh>Aggiorna catalogo</button>
</section>

<div class="dsg-session-resultbar">
  <span role="status" data-session-count>Caricamento catalogo…</span>
  <button type="button" class="md-button" data-session-pause hidden>Sospendi aggiornamenti</button>
  <span role="status" data-session-freshness>Fonte: dataset versionati · aggiornamento ogni 60s a pagina visibile</span>
</div>

<section class="dsg-session-grid" data-session-grid>
  <article class="dsg-session-empty">Caricamento delle sessioni in corso…</article>
</section>

<aside class="dsg-session-governance">
  <strong>Regola di governance</strong>
  <p>
    La vista iniziale include solo sessioni con almeno una LIGHT avviata o completata, comprese le acquisizioni fallite.
    Il filtro «Mostra pacchetti tecnici» include anche i pacchetti senza acquisizioni; i KPI restano riferiti alle sessioni con LIGHT.
    Manifest, log e ricevute restano conservati.
    Il Catalogo non certifica automaticamente manifest, transfer o publication state.
    Quando tali stati non sono rappresentati nei dataset sorgente vengono mostrati come non disponibili.
    La ricevuta di transfer riguarda il pacchetto di log, documenti e telemetria; non attesta la copia dei RAW fotografici.
  </p>
</aside>

</div>

<script src="../javascripts/scientific-data-engine.js?v=receipts-20261223"></script>
<script src="../javascripts/scientific-session-explorer.js?v=receipts-20261223"></script>
