# BKL-046 · Centro e periferia SkyMapper–DECam a scala comune

Ho suddiviso ogni ritaglio periferico in nove riquadri con lo stesso passo angolare del [ritaglio centrale](BKL-046-MARS-DECAM-SKYMAPPER-CONFRONTO-v1.md). Ogni sottotessera misura circa 42 arcsec per lato e richiede almeno otto campioni dopo le maschere comuni e l'esclusione Gaia. Il confronto usa le stesse quattro esposizioni DECam e gli identificativi delle esposizioni SkyMapper presenti in entrambe le regioni. Per ogni riquadro periferico, ho ricalcolato il valore centrale usando gli stessi indici delle sottotessere utilizzabili.

| Campo | Esposizioni SkyMapper condivise | Riquadri periferici valutabili | Spearman centrale abbinato | Spearman periferico |
| --- | ---: | ---: | ---: | ---: |
| Orion | 1 | 3 / 9 | −0,976 a −0,517 | +0,571 a +0,950 |
| M20 | 2 | 8 / 9 | +0,976 a +1,000 | −0,070 a +0,857 |

La differenza osservata tra centro e periferia persiste a pari scala e usando gli stessi indici di sottotessera. In Orion persiste anche il cambio di segno. Il confronto abbina le esposizioni e la geometria relativa, mentre i CCD SkyMapper e le singole posizioni valide possono differire. Nessun riquadro periferico conserva tutte le 16 sottotessere richieste per la verifica con quadrante escluso. Le correlazioni riportate usano quindi le mediane prima della sottrazione del piano.

Questi risultati circoscrivono la diagnostica e non attribuiscono il gradiente a una causa. Restano aperti supporto completo, risposta di banda, PSF e incertezza della misura diffusa. Nessuna chiusura scientifica.

- SHA-256 archivio H di `BKL046-MARS-DECam-SkyMapper-scala-comune-v1.zip` `b84adb9b06e10ea951c850ba0888a16e1b1f2e416f687f2a19ce2a2006a7c0f7`
- SHA-256 riscontro abbinato `ffedad629aa0834c397d16500d86d6813b422192e85afec3b929c91006d4c300`
