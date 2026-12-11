# BKL-046 · Sensibilità alle annate nel confronto ZTF di M20

Il controllo retrospettivo ricollega le 19 coppie dei due rapporti per anno, gruppo e identificativi delle visite. Verifica 38 visite distinte e lo stesso numero di campioni sul supporto comune per coppia. Riesegue la statistica robusta basata sulla MAD e quella sui secondi momenti, con e senza la correzione per la struttura condivisa.

| Misura | Mediana lunare, escludendo un anno alla volta (DN²) | Mediana delle mediane lunari per anno (DN²) |
| --- | ---: | ---: |
| Quadrato della MAD riscalata | +18,82–+41,15 | +18,82 |
| Secondo momento con correzione | +4,88–+11,04 | +9,25 |

Entrambe le mediane lunari restano positive alle esclusioni. Nei tre anni che hanno sia coppie lunari sia controlli, la differenza tra le mediane dei due gruppi cambia segno.

| Anno | Coppie Luna / controllo | Contrasto robusto (DN²) | Contrasto dei secondi momenti corretti (DN²) |
| --- | ---: | ---: | ---: |
| 2023 | 2 / 1 | −43,10 | +19,54 |
| 2024 | 3 / 2 | +25,58 | +19,36 |
| 2025 | 6 / 1 | −9,36 | −28,21 |

La sensibilità del punto zero a ±0,1 mag conserva i segni dei contrasti annuali corretti. Nel riferimento descrittivo, fra 210 riallocazioni entro anno con numerosità fisse, 98 raggiungono o superano il contrasto corretto osservato. Le assegnazioni di gruppo sono osservative e i controlli annuali sono pochi. Questo esercizio non attribuisce l'effetto alla Luna e non separa PSF e campionamento sub-pixel. Restano aperti i criteri scientifici.

Le due esecuzioni producono lo stesso risultato. L'archivio include le due sorgenti con le rispettive impronte. Da archivio estratto, passare al generatore la directory delle fonti e il percorso di un nuovo file di uscita. [Protocollo](protocollo.json) · [Riscontro](riscontro.json) · [Generatore](misura.py)