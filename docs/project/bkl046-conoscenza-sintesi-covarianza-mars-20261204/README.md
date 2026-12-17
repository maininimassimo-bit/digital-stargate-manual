# BKL-046 — Aggiornamento del file di conoscenza

Il [manifest](conoscenza.json) collega 12 nuovi riscontri alle copie su H:, al commit riletto e alla [matrice v697](../bkl046-matrice-chiusura-v697/README.md). La matrice conserva 7 famiglie, 25 assi, 19 criteri finali aperti e il censimento di 4.920 requisiti. Nessuna chiusura scientifica in questo aggiornamento.

| Ambito | Evidenza acquisita | Verifica residua |
| --- | --- | --- |
| Rumore e flusso | Nelle differenze fra pose quasi coincidenti, la covarianza a corto raggio si riduce sia in N11B sia in GO-9433. Per la sorgente F660N esaminata, la covarianza stimata dalle differenze aumenta il contributo di incertezza fotometrica del 2,45–2,98% nella visita 01 e dell'1,55–1,64% nella visita 02 rispetto agli ERR diagonali in ingresso. | Misurare errori condivisi, fondo e PSF con riferimenti indipendenti. Le stime condizionali non danno significatività al contrasto. |
| Centratura e fondo | Su N11B F660N nessuna delle quattro alternative di centro comune inverte il segno delle differenze. Il fondo ha un impatto maggiore nell'intervallo esaminato. | Verificare sistematici comuni, errori oltre lo scarto campionato e trasferibilità su campi indipendenti. |
| MARS e riferimento | Il controllo numerico lega l'identità alla fase post-SPFC. Orion ha copertura completa nello screening R s08. M20 è un controllo negativo e il messaggio generico del wrapper rimane inconcludente. | Custodia del riferimento e delle uscite native, condizioni di accettazione revisionate e diagnosi di copertura legata alla prenotazione. |
| Gaia e risposta ZTF r | I quattro XPSD Small Set sono stati riletti integralmente. La curva XSPD è verificata sugli spettri campionati e mostra sensibilità alla convenzione di pesatura, maggiore di quella alla griglia da 2 nm. | Confermare i file effettivi nel profilo e la disponibilità Gaia, l'associazione filtro/QE e la convenzione usata da SPFC. |
| Coordinamento | Il dossier scientifico stabilisce una prova distinta dalla qualifica UI v13. Nessuna prova nativa è stata avviata in questo aggiornamento. | Riconciliare la prenotazione v12 trattenuta, qualificare v13 e ammettere il soggetto scientifico revisionato tramite R4. |

La sintesi precedente resta raggiungibile nel manifest. Il passaggio completo del materiale storico su GitHub e la chiusura scientifica restano aperti.
