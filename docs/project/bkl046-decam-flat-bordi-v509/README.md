# BKL-046 — Trasferimento ai bordi dei master flat DECam S12

Ho verificato tre master flat r del 2023, con lo stesso rivelatore S12 e i checksum FITS validi. Il fattore di scala è stimato soltanto nel centro. La valutazione usa blocchi da 16 pixel e confronta il flat scalato con una previsione costante sugli stessi blocchi.

| Distanza dal bordo | P95 relativo del flat | Confronti in cui il flat riduce il P95 |
| --- | ---: | ---: |
| 0–64 px | 0,1187–0,1212% | 12/12 |
| 64–128 px | 0,0630–0,0679% | 12/12 |
| 128–256 px | 0,0620–0,0655% | 12/12 |
| Centro | 0,0616–0,0630% | 12/12 |

Tutti i blocchi previsti hanno superato la soglia dell'80% di copertura congiunta. Nei primi 64 pixel il P95 è circa doppio rispetto al centro. I 12 confronti riutilizzano le stesse tre mappe e i blocchi di bordo vengono valutati con due stime ottenute dal centro. Gli header indicano insiemi di calibrazione a monte condivisi. Il risultato quantifica il trasferimento relativo di queste mappe. Restano da verificare la calibrazione indipendente, l'applicazione alle immagini scientifiche e la prova nativa. L'asse DIFFUSE_BACKGROUND/2 rimane aperto.

La replica è identica all'originale. PixInsight è rimasto chiuso.