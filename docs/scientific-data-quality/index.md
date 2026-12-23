---
description: Leggi il punteggio di qualità dei dati osservativi insieme a copertura, affidabilità ed esclusioni per interpretare le sessioni del catalogo.
---

<link rel="stylesheet" href="../styles/scientific-data-quality.css">
<script type="module" src="../javascripts/scientific-data-quality.js?v=utf8-20261223"></script>

<div class="dsg-dq-center">
<div class="dsg-dq-refresh">
  <button type="button" class="md-button" data-quality-pause hidden>Sospendi aggiornamenti</button>
  <span role="status" data-quality-status>Verifica dei dati in corso…</span>
</div>

<section class="dsg-dq-hero">
<!-- DSG:IMMERSIVE-SCENE -->
  <div class="dsg-dq-intro">
    <span>BKL-041 · SCIENTIFIC DATA QUALITY</span>
    <h1>Qualità scientifica, spiegata</h1>
    <p>Projection read-only aggiornata dalla pipeline di importazione. Score, confidence, coverage, decomposition ed exclusions vengono mostrati insieme e verificati contro il catalogo corrente.</p>
  </div>
  <div class="dsg-quality-trend" data-quality-trend role="group" aria-label="Score delle sessioni per setup"><h2>Score nel tempo</h2><p role="status">Verifica dei dati in corso…</p><noscript>Attiva JavaScript per visualizzare il grafico.</noscript></div>
</section>

<section class="dsg-dq-notice" aria-label="Stato sperimentale">
  <strong>Capability sperimentale validata; profilo non pronto per l’uso produttivo.</strong>
  <p>F5 valuta automaticamente l’intera cohort reale e pubblica i gap di readiness. I valori disponibili non sono ranking, soglie di qualità, giudizi sull’immagine o decisioni di accettazione.</p>
  <p>La copertura temporale della guida è indicata come non disponibile quando manca il denominatore: l’RMS può essere disponibile anche senza una percentuale temporale misurabile. La copertura complessiva delle evidenze resta un indicatore del modello sperimentale.</p>
</section>

<div data-scientific-data-quality>
  <section class="dsg-dq-panel" aria-live="polite">
    <h2>Verifica della projection…</h2>
    <p>Il portale sta controllando identity, authority e corrispondenza SHA-256 con il catalogo scientifico.</p>
  </section>
</div>

<section class="dsg-dq-panel dsg-dq-boundary">
  <span>AUTHORITY BOUNDARY</span>
  <h2>Informazione analitica, non comando</h2>
  <p>Questa pagina non accetta o rifiuta sessioni, non genera raccomandazioni e non dispone di remediation o device command. La Safety Authority rimane nei sistemi e negli interlock fisici locali.</p>
</section>
</div>

## Copertura temporale della guida

La copertura confronta gli intervalli delle esposizioni LIGHT con gli intervalli sostenuti da campioni PHD2 validi. Il metodo `DSG-GUIDING-LIGHT-TEMPORAL-1.0` esclude assestamenti, pause, errori e vuoti superiori a tre esposizioni della camera di guida. Non estende i campioni fino ai bordi della posa. La scheda mostra i secondi coperti e quelli totali. Una percentuale bassa indica una copertura documentata limitata; non prova da sola che il telescopio fosse privo di guida.

Log incompleti, tempi ambigui o orologio condiviso non documentato rendono la copertura non disponibile. Il calcolo viene ripetuto automaticamente dalla pubblicazione del catalogo. Il profilo di scoring resta sperimentale: la nuova evidenza può modificare confidence e copertura aggregata, senza autorizzare uso produttivo o azioni operative.
