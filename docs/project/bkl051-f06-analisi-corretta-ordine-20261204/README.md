# BKL-051 F06 — stima corretta per l’ordine e sensibilità alla deriva

Il calcolo usa la variante di laboratorio già verificata con telemetria e header sintetici. Per ciascuna sessione stima i contrasti condizionati di pausa e cambio di durata sui 16 blocchi connessi. Include effetti additivi del quartetto e della posizione nel quartetto. La prima posa e le due coppie disgiunte delle pose successive restano tre esiti distinti. I quattro blocchi di riconnessione per sessione restano fuori da questa stima.

| Controllo sintetico | Sessione 1 | Sessione 2 |
|---|---:|---:|
| Errore massimo sugli effetti con deriva d’ordine additiva | 2,6 × 10⁻¹⁴ | 2,7 × 10⁻¹⁴ |
| Errore massimo del modello base con deriva quadratica aggiunta | 1,49 | 1,12 |
| Errore massimo con il termine quadratico incluso | 7,8 × 10⁻¹⁴ | 7,1 × 10⁻¹⁴ |
| Ristime con omissione di un blocco e rango completo | 16/16 | 16/16 |

Il modello base lascia due gradi di libertà residui per sessione. Aggiungere il termine quadratico ne lascia uno. L’omissione dei blocchi è una verifica di sensibilità e non produce un intervallo di confidenza. Il rapporto conserva i contrasti aggiustati, gli esiti delle coppie successive e la sensibilità delle stime all’omissione. Le prove con il disegno precedente senza rango completo, una misura mancante, un blocco duplicato e un valore non finito vengono respinte in entrambe le sessioni.

Il collaudo opera su misure di profilo sintetiche e non dimostra l’entità della deriva sul sensore. Il disegno operativo, l’ammissibilità R4 e la conclusione scientifica restano aperti. Le repliche del rapporto coincidono su K:.

[Sequenza e telemetria della variante di laboratorio](../bkl051-f06-variante-ordine-telemetria-20261204/README.md)
