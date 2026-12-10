# BKL‑046 · Qualifica del pilota MARS/MGC

Aggiornamento dell’11 dicembre 2026 per il pilota DECam r di Orione. L’inventario della milestone conserva 4.920 requisiti, 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. Le evidenze qui riportate riguardano il percorso di correzione MGC. [Contesto scientifico](README.md) · [Custodia e rapporto](CUSTODIA-E-RAPPORTO.md)

| Controllo | Evidenza verificata in replica | SHA‑256 del riscontro |
|---|---|---|
| Chiusura e rapporto nella stessa esecuzione | Il testimone Qt originale è stato chiuso normalmente. La misura ha coperto 8.376.324 pixel su prodotti XISF sintetici. Il rapporto firmato è stato riletto e verificato prima del rilascio degli handle. | `0fafa6c7a49c319bc8360a858067506edbf63484888d69e3d8f9914dd12218ba` |
| Controlli prima della firma | Il lettore ha verificato il FITS di Orione e il legame tra script, profilo, mandato di avvio e ricevuta di consumo. Ha respinto alterazioni del verbale, del modello e del riscontro della finestra. | `3b981ecfb159dd16c9f935c10db8cbf90fa60d39f2a78fa1a8e6c1f0707ce95a` |
| Canale grafico | Tre riscontri della stessa finestra Qt sono stati confermati sulla named pipe Win32. Una risposta riusata, un’identità difforme, un’iscrizione in scadenza e una prenotazione cambiata sono state respinte. | `65d7678146ca35f0bdc0ba0022fdf02a52ae7ab6ab6f9f63f17351cc0cde85f6` |
| Ordine delle revisioni | La firma RQ fa riferimento all’impronta dell’esatta ricevuta ARB. Il collaudo ha usato chiavi effimere e ha respinto una ricevuta ARB assente, invalida o diversa. | `7811f6d3ff484b1c53f3e48941c3b44d0183393f835118262fc1e991cca87812` |
| Pacchetto di qualifica SCM | La prova dai file estratti ha ottenuto tre riscontri grafici, due firme DPAPI e la ricevuta di rilascio del registro R4 di prova. Il processo di prova operava con il token interattivo. | `7965b716485a99769725f905a9ba48e79e0fe24081ab6ba3bfab2613e33b6c4f` |

La qualifica in sessione 0 attende il consenso Windows. Per la prova nativa servono inoltre l’attestazione specifica, le ricevute operative ARB e RQ e l’ammissione R4. La validazione scientifica richiede ancora che PixInsight produca le due immagini dalla stessa invocazione e che vengano verificati la formula di correzione e il significato fisico della scala numerica. [Coordinamento e attestazioni](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)
