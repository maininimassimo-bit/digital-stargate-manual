# BKL-046 · Trasferimento spaziale del fondo in due terzetti M20

Il confronto usa gli stessi campioni validi nelle tre pose di ciascun terzetto (1.786 nel 2024 e 1.582 nel 2026). Sullo stesso anello della misura precedente, ogni quadrante è escluso interamente dal fit. Sugli altri tre quadranti si stimano una costante e un piano lineare est–nord con minimi quadrati. La metrica di confronto è la mediana dell'errore assoluto punto per punto nel quadrante escluso.

| Terzetto | Mediane del contrasto luminoso nei quadranti | Quadranti con errore più basso usando il piano |
| --- | ---: | ---: |
| 2024, rispetto alla media dei due controlli scuri | +573,15…+587,26 DN | 4/4 |
| 2026, rispetto al controllo scuro interpolato nel tempo | +662,57…+664,08 DN | 2/4 |

Nel 2024 il piano riduce l'errore mediano di circa 0,94–3,27 DN secondo i valori non arrotondati. Nel 2026 migliora il risultato in due quadranti e lo peggiora negli altri due. Il drift fra i due controlli scuri del 2026 ha mediane di quadrante da +189,80 a +195,49 DN. Entrambi i terzetti conservano un aumento su tutti i quadranti e il vantaggio del piano dipende dal terzetto. I punti condividono le stesse pose e non forniscono incertezze indipendenti. La misura in DN e su un solo campo non distingue cause atmosferiche, risposta strumentale e altre variazioni fra visite e non quantifica la conservazione del segnale diffuso.

L'archivio contiene i dodici FITS, gli indici con hash e il lettore congelato nei percorsi attesi dal protocollo. Eseguire con il runtime scientifico della VM e un nome di uscita assente.

    python -I -S -B misura.py . replica.json

La replica va confrontata byte per byte con riscontro.json. I piani originari e i recuperi sono documentati nei due rapporti precedenti.

- [Terzetto riservato 2024](../bkl046-ztf-m20-held-triplet-20261208/README.md)
- [Terzetto esterno 2026](../bkl046-ztf-m20-bracketed-triplet-2026-20261208/README.md)
