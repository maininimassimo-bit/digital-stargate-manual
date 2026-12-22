---
title: Documentation Center
description: Catalogo visuale e Search Center della documentazione Digital StarGate.
---

<style>
@import url("../styles/documentation-center.css");
@import url("../styles/search-center.css");
</style>

<div class="dsg-documentation-center" data-dsg-documentation-center>

<section class="dsg-documentation-hero">
<!-- DSG:IMMERSIVE-SCENE -->
  <span class="dsg-documentation-hero__eyebrow">DIGITAL STARGATE · DOCUMENTATION CENTER</span>
  <h1>Tutta la documentazione, organizzata per dominio</h1>
  <p>
    Catalogo visuale del patrimonio documentale Digital StarGate. Questa pagina facilita
    l’accesso ai contenuti, mentre i documenti tecnici sottostanti restano le fonti autorevoli.
  </p>
  <div class="dsg-documentation-actions">
    <a href="#enterprise-search-center">⌕ Enterprise Search Center</a>
    <button type="button" data-dsg-doc-search>Ricerca rapida Material</button>
    <a href="../roadmap/">Apri la roadmap</a>
    <a href="../architecture/">Architecture Center</a>
    <a href="../scientific-platform/">Scientific Platform</a>
  </div>
</section>

<div class="dsg-documentation-kpis">
  <div class="dsg-documentation-kpi"><span>PERCORSI PRINCIPALI</span><strong>6</strong><small>Information architecture UI 7.0</small></div>
  <div class="dsg-documentation-kpi"><span>ARCHITECTURE PACKAGE</span><strong data-doc-kpi-ap-count>—</strong><small data-doc-kpi-ap-range>Caricamento roadmap…</small></div>
  <div class="dsg-documentation-kpi"><span>PACKAGE ATTIVI</span><strong data-doc-kpi-active-ap>—</strong><small>Stato derivato dalla roadmap governata</small></div>
  <div class="dsg-documentation-kpi"><span>PACKAGE CORRENTE</span><strong data-doc-kpi-current-package>—</strong><small data-doc-kpi-current-note>Caricamento projection…</small></div>
</div>

<section class="dsg-documentation-section" id="enterprise-search-center">
  <span>ENTERPRISE FEDERATED SEARCH</span>
  <h2>Search Center</h2>
  <p>Ricerca contemporaneamente nella documentazione versionata e nel catalogo delle sessioni scientifiche. La ricerca nativa di Material resta disponibile per la consultazione rapida del portale.</p>

  <p>Per limitare la ricerca a una sezione, scrivi <code>section:Operations</code> oppure <code>section:"Manuale tecnico"</code> nel campo di ricerca. Puoi aggiungere un termine, per esempio <code>section:Operations Manciano</code>. Ogni pagina mostra fino a 50 risultati. Puoi cambiare pagina sopra o sotto l’elenco, condividere il link alla pagina corrente ed esportare i risultati visualizzati. Durante l’aggiornamento dei risultati, i comandi di esportazione e condivisione restano disattivati. Nei dettagli, premi Esc per tornare alla voce selezionata.</p>

  <div class="dsg-search-center" data-dsg-search-center>
    <section class="dsg-search-center__panel" aria-labelledby="dsg-search-title">
      <div>
        <p class="dsg-kicker">Documentation + Scientific Platform</p>
        <h3 id="dsg-search-title">Ricerca unificata della piattaforma</h3>
      </div>

      <label>
        <span class="visually-hidden">Testo da cercare</span>
        <input class="dsg-search-center__query" type="search" data-search-query placeholder="Cerca target, sessione, architettura, procedura o componente…" autocomplete="off">
      </label>

      <div class="dsg-search-center__filters" role="group" aria-label="Filtri di ricerca">
        <label>Tipo
          <select data-search-type>
            <option value="">Tutti i tipi</option>
          </select>
        </label>
        <label>Anno
          <select data-search-year>
            <option value="">Tutti gli anni</option>
          </select>
        </label>
        <label>Target
          <select data-search-target>
            <option value="">Tutti i target</option>
          </select>
        </label>
        <label>Qualità
          <select data-search-quality>
            <option value="">Tutti gli stati</option>
          </select>
        </label>
      </div>

      <div class="dsg-search-center__toolbar">
        <div>
          <p data-search-status role="status">Caricamento degli indici federati…</p>
          <p data-search-stats></p>
        </div>
        <button class="dsg-search-center__reset" type="button" data-search-reset>Reimposta filtri</button>
      </div>
    </section>

    <section class="dsg-search-center__results" data-search-results aria-label="Risultati della ricerca">
      <div class="dsg-search-center__empty">Preparazione del Search Center…</div>
    </section>
  </div>

  <div class="dsg-documentation-note">
    Il Search Center usa l’indice generato dal plugin Search di MkDocs per la documentazione e lo Scientific Data Engine per le sessioni scientifiche. I dataset JSON restano proiezioni e lo Scientific Data Engine rimane l’unico access layer condiviso per i dati scientifici.
  </div>
</section>

<section class="dsg-documentation-section">
  <span>ESPLORA PER DOMINIO</span>
  <h2>Centri principali</h2>
  <div class="dsg-documentation-grid">
    <a class="dsg-documentation-card" href="../roadmap/">
      <span>PROGRAMMA</span><strong>Roadmap &amp; Milestone</strong><p>Stato del programma, package correnti, milestone e release.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../architecture/">
      <span>ARCHITETTURA</span><strong>Architecture Center</strong><p>AP, ADR, capability, assessment, validation e governance.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card is-featured" href="../scientific-platform/">
      <span>PIATTAFORMA SCIENTIFICA</span><strong>Dati, sessioni e provenance</strong><p>Catalogo osservazioni, importer, manifest, analytics e readiness governati.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../status/">
      <span>OBSERVATORY</span><strong>Stato e sessioni</strong><p>Stato osservatorio, report di sessione e indicatori operativi.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../chapters/15-automazione/">
      <span>OPERATIONS</span><strong>Procedure e automazione</strong><p>Runbook, SOP, sicurezza, manutenzione e infrastruttura.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../analytics/">
      <span>ANALYTICS</span><strong>KPI e qualità dati</strong><p>Dashboard, storico, warehouse, configurazioni e quality gate.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../developer/development-guide/">
      <span>DEVELOPER</span><strong>Sviluppo e contratti</strong><p>Guide, capability, contratti canonici e publication guidelines.</p><em>Apri →</em>
    </a>
    <a class="dsg-documentation-card" href="../chapters/01-introduzione/">
      <span>MANUALE TECNICO</span><strong>Capitoli 1–44</strong><p>Infrastruttura, strumenti, software, operations e governance.</p><em>Apri →</em>
    </a>
  </div>
</section>

<section class="dsg-documentation-section">
  <span>TIPOLOGIE DOCUMENTALI</span>
  <h2>Trova rapidamente il documento corretto</h2>
  <div class="dsg-document-types">
    <a href="../architecture/"><strong>Architecture Package</strong><span>Scope, principi, modelli e boundary.</span></a>
    <a href="../architecture/ADR-001-Session-Layer/"><strong>ADR</strong><span>Decisioni architetturali canoniche.</span></a>
    <a href="../architecture/assessments/ARB-012-AP-012-Independent-Architecture-Review/"><strong>Assessment</strong><span>Review indipendenti e baseline certificate.</span></a>
    <a href="../architecture/validation/"><strong>Validation</strong><span>Campaign, execution evidence e readiness.</span></a>
    <a href="../chapters/16-sop-avvio/"><strong>SOP &amp; Runbook</strong><span>Procedure operative e recovery.</span></a>
    <a href="../developer/platform-contracts/"><strong>Contratti</strong><span>Modelli canonici e integrazione.</span></a>
  </div>
</section>

<section class="dsg-documentation-section">
  <span>PERCORSI CONSIGLIATI</span>
  <h2>Da dove iniziare</h2>
  <div class="dsg-documentation-paths">
    <article><strong>Comprendere il progetto</strong><p>Home → Roadmap → Architecture Center → AP corrente.</p><a href="../roadmap/">Inizia dal programma →</a></article>
    <article><strong>Operare l’osservatorio</strong><p>Stato → Automazione → SOP avvio → Emergenze e recovery.</p><a href="../status/">Apri Observatory →</a></article>
    <article><strong>Lavorare sui dati scientifici</strong><p>Scientific Platform → DSDM → Importer → Readiness Gate.</p><a href="../scientific-platform/">Apri Scientific Platform →</a></article>
    <article><strong>Sviluppare il portale</strong><p>Developer Guide → Contratti → Capability → Publication Guidelines.</p><a href="../developer/development-guide/">Apri Developer →</a></article>
  </div>
</section>

<section class="dsg-documentation-section">
  <span>GOVERNANCE</span>
  <h2>Regole di consultazione</h2>
  <div class="dsg-documentation-note">
    Le dashboard e i centri di dominio sono livelli di accesso. In caso di differenze,
    prevalgono il documento tecnico versionato, il relativo stato, le evidenze e i gate approvati.
  </div>
</section>

</div>

<script src="../javascripts/scientific-data-engine.js"></script>
<script src="../javascripts/dsg-search-service.js"></script>
<script src="../javascripts/dsg-documentation-center.js?v=projection-utf8-20261222"></script>
<script src="../javascripts/dsg-search-center.js"></script>

**Scorciatoie da tastiera**

Premi `f`, `s` o `/` per cercare, `p` o `,` per tornare alla pagina precedente e `n` o `.` per passare alla successiva. Per disattivare questi tasti, deseleziona **Scorciatoie a carattere singolo** a fondo pagina. Puoi usare la barra spaziatrice sulla casella. La preferenza salvata si applica anche alle altre schede del portale aperte nello stesso profilo del browser. Se il browser impedisce il salvataggio, la scelta vale solo per la pagina corrente.
