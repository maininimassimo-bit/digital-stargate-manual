# 30 Dor A826 — tabelle di pixel effettive e ingressi per ricostruirle

Il log della riduzione ESO 1.6.1 identifica quattro ingressi PIXTABLE_REDUCED, uno per posa, con il suffisso originale _pst_0002.fits. Registra anche la creazione di PIXTABLE_COMBINED.fits e la ponderazione delle quattro pose per EXPTIME. I singoli pesi del drizzle restano da determinare.

Sono stati riletti nove DataLink ESO, relativi al cubo combinato, ai quattro grezzi e ai quattro cubi delle singole pose. Nessuna risposta collega una tabella di pixel. Il DataLink del combinato espone i quattro grezzi e sette allegati. I quattro cubi singoli sono invece identificati da DCARC1–4 nell’header del cubo combinato. Il loro header FITS conferma in ciascun caso il grezzo corrispondente e il nome interno _pst_0000.fits. La documentazione operativa ESO descrive l’eliminazione delle tabelle intermedie nel flusso di consegna degli IDP. L’esito riguarda queste pubblicazioni e lascia aperta l’eventuale esistenza di copie indipendenti. [Flusso di consegna dei prodotti MUSE](https://www.eso.org/~qc/dfos/phoenix_instances_MUSE.html)

L’inventario legge 238 righe SOF in 11 blocchi del log. Oltre alle quattro calibrazioni geometriche, di traccia, di lunghezza d’onda e astrometriche già verificate, sono state individuate **nove delle dieci** ulteriori calibrazioni richieste. È stato confrontato il nome originale nell’header FITS, poiché l’ID di archivio può essere stato assegnato dopo la generazione del file.

- **Sette file integrali archiviati su H:** estinzione, lista filtri, LSF delle pose scientifiche, righe del cielo, risposta, tellurico e cubo crepuscolare.
- **Due prefissi FITS verificati:** master bias e master flat. Entrambi coincidono per ORIGFILE. I dati completi dell’archivio sono circa 4,85 GB ciascuno.
- **Un nome ancora senza corrispondenza:** MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits, usato per la posa cielo. Il profilo delle pose scientifiche MU_GLSP_140901A_lsf_profile_slow_wfm-e.fits è presente integralmente.

Due letture hanno prodotto rapporti byte-identici. I rapporti con gli hash sono pubblicati qui. Le risposte DataLink e i FITS sono archiviati sullo storage fisico. La ricostruzione delle tabelle, la riproduzione dei pesi del drizzle e la verifica scientifica nativa restano aperte.

[Proiezione nominale dei pixel segnalati](../bkl046-30dor-a826-proiezione-ifu24-20261204/README.md)
