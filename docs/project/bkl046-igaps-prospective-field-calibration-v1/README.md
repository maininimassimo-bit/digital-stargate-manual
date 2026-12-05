# BKL-046 — Verifica prospettica della calibrazione IGAPS

Ho fissato quattro coppie puntamento e offset del 2013 dall'indice IGAPS, prima di leggere i pixel. Il tentativo iniziale riporta i settori del 2003 privi di coppie con tutti i criteri richiesti. Le quattro coppie successive sono esterne ai campi della calibrazione v105. I 32 CCD e le tre mappe di confidenza sono stati acquisiti dal mirror UCL e verificati tramite le relative impronte.

| Campo | Riquadri a 7×7 | Errore mediano trasferito | Riscalatura da 1×1 con quattro riquadri | Stima locale 7×7 con quattro riquadri |
|---|---:|---:|---:|---:|
| 7299 | 644 | 74,8% | 18,7% | 18,6% |
| 7585 | 518 | 46,4% | 30,9% | 16,1% |
| 2127 | 250 | 77,2% | 25,8% | 15,3% |
| 3079 | 536 | 96,0% | 15,8% | 17,0% |

La stima locale a 7×7 migliora il trasferimento in tutti i quattro campi e supera la riscalatura da 1×1 in tre. I riquadri e i gruppi di calibrazione possono essere dipendenti. L'unità del confronto tra campi è il puntamento. La selezione ripete la maschera del training senza catalogo Gaia. L'analisi riguarda una sola epoca e gli esiti restano in attesa di qualificazione nativa e di criteri di accettazione sulle immagini di applicazione.

Le date dei 32 header coincidono con l'indice. Il controllo esplorativo ha rilevato differenze da 1 a 2,55 secondi fra MJD-OBS e l'orario dell'indice. La misura usa la data per associare le pose e non misura tali differenze. La rettifica conserva il protocollo originale e corregge soltanto l'impronta del comparatore v105.

Riferimento per indice, CCD e mappe di confidenza. [IGAPS Imaging Data](https://www.star.ucl.ac.uk/IGAPS/images/)