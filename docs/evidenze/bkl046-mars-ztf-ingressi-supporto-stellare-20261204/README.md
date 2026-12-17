# BKL-046 MARS · Copie FITS candidate con supporto stellare

Le copie precedenti a SPFC applicavano DQ zero all'intero FITS. In entrambi i campi questa scelta eliminava almeno un pixel da ogni apertura a raggio 3 e 7 pixel del campione Gaia XP archiviato. Per la parte stellare il banco prepara due nuove copie dai FITS originari e conserva i pixel con i soli bit di sorgente ZTF 1 e 11. Le maschere DQ originali restano vincolate per impronta e consentono all'analisi di fondo di mantenere il criterio distinto DQ zero. [Guida pixel mask ZTF, sezione 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_explanatory_supplement.pdf#page=78)

| Campo | Aperture complete prima | Aperture complete nella candidata | Con almeno 75% di cielo DQ zero |
| --- | ---: | ---: | ---: |
| Orion | 0 su 255 | 255 su 255 | 224 |
| M20 | 0 su 311 | 311 su 311 | 307 |

La copia candidata conserva 234.113 pixel di sorgente aggiuntivi in Orion e 713.246 in M20. Tutti i pixel già validi sono identici bit per bit. La codifica conserva la scala precedente e ha un errore massimo di ricostruzione di 0,001953125 DN sui pixel validi. Sono stati verificati checksum FITS, sentinelle a zero positivo, 1.089 posizioni WCS per campo e riproduzione integrale dei byte. Ogni FITS porta le impronte del sorgente, della maschera e del protocollo candidato.

Le nuove copie sono archiviate su H:. Il soggetto precedente rimane intatto. Per un eventuale uso nativo occorrono un nuovo soggetto che vincoli le due impronte, il controllo dei metadati fino al prodotto XISF e la revisione del supporto aggiuntivo per SPFC e MGC. La verifica riguarda copie di ingresso e aperture ricostruite offline. Nessuna esecuzione PixInsight o richiesta R4.
