# BKL-046 — Copertura ai bordi delle pose DECam S12

Ho confrontato le tre pose r InstCal archiviate di NGC1365 con il centro di un'altra posa, usando WCS, maschere DQ e un fit addestrato nel centro. La geometria delle immagini scientifiche differisce da quella dei master flat v509. Ho usato la forma e DETSEC riportati nei FITS scientifici e classificato le distanze dal bordo dell'array. Non è stato applicato alcun master flat.

| Fascia dal bordo del bersaglio | Confronti misurabili | Blocchi accoppiati per confronto | P95 relativo al segnale mediano di addestramento |
| --- | ---: | ---: | ---: |
| 0–64 px | 0/12 | 0 | Indisponibile |
| 64–128 px | 0/12 | 0 | Indisponibile |
| 128–256 px | 12/12 | 95–635 | 0,94–1,83% |
| Centro | 12/12 | 10.379–10.661 | 0,98–1,78% |

Le due fasce più esterne non hanno sovrapposizione geometrica con il centro della posa di riferimento. Nella fascia 128–256 px il rapporto del P95 rispetto al centro della stessa coppia varia da 0,920 a 1,050. I confronti ripetono tre pose e il residuo include gli effetti di scena, interpolazione e PSF. Per verificare sulle pose il raddoppio osservato nei flat entro 64 pixel servono letture che portino la stessa scena dal bordo al centro. La replica è identica. L'asse DIFFUSE_BACKGROUND/2 rimane aperto.