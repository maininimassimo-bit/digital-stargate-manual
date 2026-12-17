# BKL-046 · Originali su fondo, rumore e PSF v713

Il lotto ripristina i byte di 20 rapporti della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono stati esaminati risultati, limiti e riferimenti d'archivio. I JSON conservano misure, condizioni e valutazioni del progetto, senza allegare immagini, sorgenti del software o archivi a cui rimandano. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 34–39 | Propagazione del rumore d'apertura, flusso su scene sintetiche e confronto con un kernel centrato e fondo stimato | La varianza dei pixel può scendere mentre l'errore del flusso sale. La risposta dipende da profilo, apertura e fondo. |
| 40–45 | Risposta del modello ABE, sottrazione e divisione, controlli appaiati e controesempio di identificabilità del fondo | I casi provano vincoli numerici o di identificabilità. La separazione di un fondo astronomico reale richiede informazioni fisiche ulteriori. |
| 117–121, 123 | Superfici integrate, rumore Poisson e lettura, covarianza, replica indipendente delle simulazioni, diagnostica dei campioni e conflitto fra metriche | I risultati di covarianza e la replica riguardano il regime simulato. Una metrica più favorevole può corrispondere a una perdita maggiore di segnale diffuso. |
| 124–125 | Riproduzione di chiamate PSF, mancate rilevazioni e confronto fra MAD ed errore di posizione | L'ottimo per errore di posizione usa la verità simulata. I casi rianalizzati non sono nuove osservazioni. |

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto precedente](../bkl046-conoscenza-drizzle-prove-v696/README.md)