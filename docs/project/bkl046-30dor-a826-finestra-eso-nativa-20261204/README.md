# BKL-046 · Finestra spettrale con EsoRex e MUSE

Sono stati ricostruiti quattro cubi con EsoRex 3.13.6 e MUSE 2.8.7, in un guest Debian 12 isolato su DSG-Shared. La ricetta è muse_scipost_make_cube con drizzle, pixfrac 0.6, reiezione cosmica median, crsigma 10 e ld 1. Le righe misurate di lunghezza d'onda, flusso, varianza, qualità e origine provengono dal pixel table AIP pubblico. La proiezione celeste TAN è sintetica. Tutti i cubi usano la stessa griglia di 16 × 21 × 113 con passo di 1,25 Å. Il confronto riguarda i dieci piani centrali.

| Margine per lato | Righe | Voxel validi | Maschera diversa | Flusso diverso | Varianza diversa |
| --- | ---: | ---: | ---: | ---: | ---: |
| 8 Å, riferimento | 22.708 | 11.368 | 0 | 0 | 0 |
| 3,125 Å | 14.563 | 11.368 | 0 | 0 | 0 |
| 1,875 Å | 12.484 | 11.368 | 0 | 12 | 12 |
| 0 Å | 9.328 | 11.014 | 354 | 1.867 | 1.867 |

Il confronto di flusso e varianza usa i voxel validi in entrambi i cubi. Il prodotto espone DATA e STAT e la maschera di validità si ricava dai valori finiti. Le estensioni DQ separate sono assenti. Il margine di 3,125 Å riduce del 35,9% le righe rispetto al riferimento e conserva esattamente i valori confrontati in questa configurazione. Il risparmio di tempo sull'elaborazione storica resta da misurare.

Il primo tentativo produceva avvisi di chiavi duplicate e un CRVAL3 diverso per ritaglio. La nuova preparazione mantiene i soli metadati spaziali nel pixel table e assegna l'asse spettrale mediante OUTPUT_WCS. Le quattro nuove uscite hanno CRVAL3 6563,73876953125 Å e CRPIX3 4. Il verificatore controlla l'unicità delle chiavi WCS, l'accordo fra DATA e STAT e gli SHA-256 emessi dal guest prima del confronto. Il rapporto JSON verificato ha SHA-256 89f1a7d15da449c8ee2e36a57642ef0f78f18c9729d00ccb286b41f8f68be36c.

I risultati qualificano il margine nella fixture AIP di riferimento. La replica A826 resta aperta per le quattro pixel table effettive e per l'ambiente storico della riduzione. Questa esecuzione non ha usato PixInsight.

[Pacchetto Debian MUSE](https://packages.debian.org/bookworm/science/cpl-plugin-muse) · [Dati pubblici AIP](https://data.aip.de/projects/musepipeline.html) · [Manuale ESO](https://ftp.eso.org/pub/dfs/pipelines/muse/muse-pipeline-manual-2.10.12.pdf#page=151)
