---
description: Esplora una sessione del catalogo Digital StarGate con i suoi metadati, le condizioni meteo e i collegamenti a fotografie e flussi di elaborazione.
---

<link rel="stylesheet" href="../styles/scientific-session-detail.css">
<link rel="stylesheet" href="../styles/scientific-session-detail-routing.css">

<div class="dsg-session-detail" data-session-detail data-session-catalog="../data/scientific-session-catalog.json">
  <section class="dsg-session-detail__hero">
<!-- DSG:IMMERSIVE-SCENE -->
    <span>DIGITAL STARGATE · SESSION DETAIL</span>
    <h1 data-detail-title>Caricamento sessione…</h1>
    <p data-detail-subtitle>Recupero dei metadati dal catalogo versionato.</p>
    <div class="dsg-session-detail__actions">
      <label class="dsg-session-detail__selector">
        <span>Sessione</span>
        <select data-detail-session-selector aria-label="Seleziona sessione"></select>
      </label>
      <a href="../scientific-session-catalog/">← Torna al Catalogo</a>
      <a href="../scientific-photo-upload/" data-session-photo-upload>Aggiungi foto e workflow</a>
      <a href="../scientific-platform/">Scientific Platform</a>
      <a href="../scientific-platform-intelligence/">Scientific Intelligence</a>
    </div>
  </section>

  <section class="dsg-session-detail__summary" data-detail-summary></section>

  <section class="dsg-session-detail__section">
    <span>SESSION OVERVIEW</span><h2>Metadati principali</h2><div class="dsg-session-detail__grid" data-detail-metadata></div>
  </section>

  <section class="dsg-session-detail__section">
    <span>WEATHER CONDITIONS</span><h2>Condizioni meteo della sessione</h2>
    <div class="dsg-session-weather" data-detail-weather></div><div class="dsg-session-weather-detail" data-detail-weather-detail></div>
    <div class="dsg-session-weather-chart" data-detail-weather-chart hidden><div class="dsg-session-weather-chart__legend"><span>Temperatura</span><span>Umidità</span><span>Dew point</span></div><svg viewBox="0 0 1000 260" role="img" aria-label="Andamento meteo CloudWatcher della sessione" data-detail-weather-svg></svg></div>
    <p class="dsg-session-detail__note" data-detail-weather-note></p>
  </section>

  <section class="dsg-session-detail__section">
    <span>GUIDING PERFORMANCE</span><h2>Andamento guida della sessione</h2>
    <div class="dsg-session-guiding" data-detail-guiding></div>
    <div class="dsg-session-guiding-chart" data-detail-guiding-chart hidden><div class="dsg-session-guiding-chart__legend"><span>RA</span><span>DEC</span><span>Errore totale</span></div><svg viewBox="0 0 1000 280" role="img" aria-label="Andamento guida PHD2 della sessione" data-detail-guiding-svg></svg></div>
    <p class="dsg-session-detail__note" data-detail-guiding-note></p>
  </section>

  <section class="dsg-session-detail__section">
    <span>KNOWLEDGE GRAPH</span><h2>Relazioni della sessione</h2><div class="dsg-session-graph" data-detail-graph></div>
    <p class="dsg-session-detail__note">Transfer indica il pacchetto documentale inviato da EAGLE al repository: dimensioni e SHA-256 sono verificati contro il manifest, senza attestare la copia dei RAW fotografici. Il grafo comprende anche le immagini pubblicate nella gallery; le associazioni alle sessioni sono dichiarate dall’autore e un workflow parziale non prova l’esecuzione o il contributo dei singoli frame.</p>
  </section>

  <section class="dsg-session-detail__section"><span>DATA LINEAGE</span><h2>Catena informativa corrente</h2><button type="button" data-detail-publication-refresh>Aggiorna catena informativa</button> <button type="button" data-detail-pause hidden>Sospendi aggiornamenti</button><p class="dsg-session-detail__note" role="status" data-detail-pause-state></p><p class="dsg-session-detail__note" role="status" data-detail-publication-status></p><p class="dsg-session-detail__note">Scientific assets mostra le versioni pubblicate attualmente associate alla sessione nella gallery, con associazione dichiarata dall’autore. L’inventario dei RAW fotografici e il contributo dei singoli frame restano non attestati. Catalogo, pacchetto di sessione e gallery vengono riletti all’apertura, al ritorno sulla pagina, ogni minuto mentre è visibile e su richiesta. La pausa sospende le verifiche automatiche successive. Una verifica già avviata può concludersi e il comando Aggiorna resta disponibile.</p><div class="dsg-session-lineage" data-detail-lineage></div><div class="dsg-session-detail__sources" data-detail-publications></div></section>
  <section class="dsg-session-detail__section"><span>EVIDENCE &amp; SOURCES</span><h2>Collegamenti autorevoli</h2><div class="dsg-session-detail__sources" data-detail-sources></div></section>
  <section class="dsg-session-detail__error" data-detail-error hidden></section>
</div>

<script src="../javascripts/scientific-data-engine.js"></script>
<script src="../javascripts/scientific-photo-api.js"></script>
<script src="../javascripts/scientific-session-publication.js"></script>
<script src="../javascripts/scientific-session-transfer.js"></script>
<script src="../javascripts/scientific-session-detail-routing.js"></script>
<script src="../javascripts/scientific-session-detail.js"></script>
<script src="../javascripts/session-coordinate-overlay.js"></script>
