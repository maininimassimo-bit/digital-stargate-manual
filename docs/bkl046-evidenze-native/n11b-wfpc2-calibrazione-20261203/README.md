# BKL-046 · Scala fotometrica nominale di N11B

Per entrambe le pose WFPC2 ho recuperato da MAST le tabelle fotometriche c3m e le corrispondenti c3t indicate da PHOTTAB. Le tabelle hanno gli stessi valori in tutte le colonne. La risposta di WF3 ricostruisce PHOTFLAM a 1,461373 × 10⁻¹⁶ erg cm⁻² s⁻¹ Å⁻¹ per conteggio/s, contro 1,461381 × 10⁻¹⁶ negli header. La conversione per una riga usa l'integrale della risposta pesata per la lunghezza d'onda e la risposta alla riga. [Guida STScI alla calibrazione WFPC2](https://www.stsci.edu/instruments/wfpc2/Wfpc2_dhb/wfpc2_ch34.html)

La tabella riporta il rapporto fra le ampiezze nominali del contrasto WFPC2 e DeMCELS nelle aperture complete. Il confronto usa la conversione DeMCELS pubblicata e valuta la sensibilità a velocità, area del pixel, posa e contributo [N II] nelle due bande. [Calibrazione DeMCELS](https://arxiv.org/html/2409.04846v1#S4)

| Apertura | Tessera T11 | Tessera T12 |
| --- | ---: | ---: |
| 3″ | 1,35–1,55 | 1,26–1,45 |
| 5″ | 0,98–1,46 | 1,05–1,55 |

Gli intervalli sono gli estremi di scenari espliciti. A 3″ l’ampiezza nominale WFPC2 resta più alta in tutti gli scenari. La conversione applicata a WFPC2 attribuisce alla miscela di righe anche il continuo ancora presente in F656N e suppone rapporti di riga costanti tra apertura e fondo. La correzione [N II] su DeMCELS è una sensibilità attorno alla conversione pubblicata. L’ampiezza fisica richiede ancora un controllo del continuo, delle PSF e delle incertezze. Nessuna prova PixInsight.

Il riscontro conserva gli URL e gli SHA-256 dei quattro FITS fotometrici verificati su H:. Per riprodurre usare `verifica.py` con cartella di uscita contenente le quattro tabelle, runtime con NumPy e Astropy e radice dell'archivio coordinatore.
