# BKL-046 · Griglia estesa della PSF empirica in M20

Il precedente esperimento sceglieva spesso il fattore minimo 0,90. Il nuovo protocollo ha fissato una griglia da 0,65 a 1,10 e confrontato due criteri di selezione. Il primo minimizza il residuo del timbro visita per visita. Il secondo sceglie un fattore comune alle due visite minimizzando lo scarto fotometrico. Le scelte usano soltanto la metà di addestramento. L'altra metà del cielo resta riservata, lungo RA e Dec, in entrambe le direzioni.

Restano 27 delle 30 stelle isolate originali su dieci visite, con 13 o 14 stelle di verifica per partizione. La griglia estesa sceglie un fattore inferiore a 0,90 in 22 dei 40 confronti visita–partizione. Il residuo di verifica rispetto alla griglia precedente cala in 12 confronti, resta uguale in 18 e cresce in 10. La riduzione mediana è zero.

| Selezione rispetto alla PSF nominale | Scarto fotometrico assoluto mediano più basso | P90 dopo rimozione dell'offset più basso | Variazione mediana dello scarto assoluto |
| --- | ---: | ---: | ---: |
| Griglia estesa, residuo per visita | 3/20 | 3/20 | +0,0232 mag |
| Griglia estesa, scarto per coppia | 13/20 | 12/20 | −0,00205 mag |

Il fattore comune scelto per ripetibilità raggiunge il massimo 1,10 in 13 confronti su 20. Il vantaggio mediano è piccolo e riguarda stelle isolate nelle stesse cinque coppie di visite. Le quattro partizioni condividono stelle e visite e i conteggi sono descrittivi. Il risultato lascia aperti il comportamento al limite superiore, l'accuratezza assoluta, il trasferimento a epoche indipendenti e la PSF nelle scene affollate.

Il driver riproduce byte per byte il rapporto storico con la griglia stretta, mentre valuta la griglia estesa sugli stessi dati FITS già archiviati. La seconda esecuzione riproduce il nuovo rapporto. Nessuna prova PixInsight e nessuna chiusura scientifica.

Per riprodurre in DSG-Shared, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con queste quattro directory, nell'ordine indicato, e un percorso JSON di uscita ancora assente.

1. O:\BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207
2. O:\BKL046-ZTF-M20-PSF-Stelle-Reali-20261207\fonti
3. O:\BKL046-ZTF-M20-Recupero-IRSA-Alternativo-20261207
4. O:\BKL046-ZTF-Orion-FWHM-Fit-Riservato-20261207

Eseguire sintesi.py sul JSON nuovo per riprodurre le tabelle. Il protocollo contiene i pin del driver e del rapporto storico, e il driver storico verifica a catena il protocollo precedente e gli ingressi.