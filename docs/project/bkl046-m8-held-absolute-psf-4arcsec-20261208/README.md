# M8 · Verifica della PSF nominale a 4″

Per ciascuna visita ZTF e per ciascun CCD e banda VPHAS+, le metà nord e sud si alternano in addestramento e verifica. Il kernel gaussiano è determinato dalla larghezza stimata nella metà di addestramento. Su ciascuna stella esclusa si confronta il flusso racchiuso entro 1″, 2″ e 3″, normalizzato al flusso entro 5″, con un riferimento gaussiano a 4″ FWHM integrato sul pixel nativo nella stessa fase subpixel.

Il criterio richiede almeno otto stelle accettate per partizione, errore mediano con segno entro 3 punti percentuali e 90° percentile dell'errore assoluto entro 8 punti in tutte le aperture. Le misure usano la confidenza VPHAS+ almeno 90 e la maschera stellare ZTF, con i bit 1 e 11 ammessi come nella misura della larghezza precedente. Il kernel richiede almeno il 95% della massa sui pixel ammessi nell'area delle aperture.

| Dati | Partizioni | Stelle insufficienti | Misurabili | Entro entrambe le tolleranze | Peggior P90 tra partizioni misurabili |
| --- | ---: | ---: | ---: | ---: | ---: |
| ZTF r, sei visite | 12 | 0 | 12 | 12 | 5,70 punti percentuali |
| VPHAS+ NB659 | 12 | 3 | 9 | 2 | 27,31 punti percentuali |
| VPHAS+ r | 12 | 0 | 12 | 8 | 25,31 punti percentuali |
| VPHAS+ i | 12 | 0 | 12 | 6 | 9,26 punti percentuali |

Il controllo sintetico copre tre fasi subpixel su ciascuna delle due scale native. Per i sei casi corretti l'errore massimo è inferiore a 0,026 punti percentuali. Un kernel volutamente troppo largo produce errori di 13,67–14,44 punti percentuali nei sei controlli negativi.

L'esito sostiene il riferimento stellare ZTF a 4″ sui dati provati. Il requisito comune VPHAS+–ZTF resta aperto. Il test non valuta fotometria assoluta, risposta del segnale diffuso o ammissione PixInsight. Si conservano anche i casi con stelle insufficienti.

Riprodurre con `verifica.py <FITS-VPHAS> <FITS-ZTF> <rapporto>` e `controllo-sintetico.py <rapporto-controllo>`. Usare percorsi di output nuovi. I due rapporti sono stati verificati con una seconda esecuzione.
