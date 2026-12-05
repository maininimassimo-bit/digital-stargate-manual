# BKL-046 · Risposta fotometrica UVIS/F814W

Il rendiconto collega 13 rapporti verificati agli assi NOISE_FLUX/3, PSF_PIXEL/2 e PSF_PIXEL/3. Per PSF_PIXEL/2 il collegamento riguarda la fase subpixel. Per PSF_PIXEL/3 riguarda posizione e messa a fuoco in F814W. Ellitticità, orientazione e ampiezza cromatica restano da verificare.

- In tre campi retrospettivi i modelli NGC2808 e Omega raggiungono la copertura nominale in 18 condizioni. Nei due campi prospettici i criteri relativi congelati sono soddisfatti in 12 condizioni. Resta da fissare l'ampiezza assoluta accettabile.
- Il passaggio separato con PAM conserva i conteggi di copertura in tutte le 12 condizioni. Restano da qualificare la correzione d'apertura e le sistematiche assolute.
- Le 30.800 valutazioni su griglia PSF sono simulazioni. Su pixel stellari reali con esclusioni artificiali, il veto pesato intercetta tutte le cinque perdite sopra soglia diagnostica nel nucleo.
- Con maschere naturali e riferimento integro si contano nove confronti, cinque sorgenti Gaia e tre campi. Un rapporto di circa 0,858 è respinto dal veto e un secondo confronto respinto resta entro la soglia diagnostica del 5%. Centratura, fase subpixel e scala del flusso possono contribuire alle differenze. Il campione è insufficiente per stimare un tasso d'errore operativo.

Due riproduzioni restituiscono lo stesso pacchetto byte per byte. L'archivio H è stato riletto e verificato.

| Artefatto | SHA-256 |
| --- | --- |
| BKL046-riconciliazione-UVIS-risposta-v1.zip | 4bb8cb5566b262df3c23662820942b852f653b62fd746b33b608113ede555145 |
| rendiconto.json | 0c9432a3041689b84c3f0acf11c3e08cd7aff118b3a234ef30b5b742629141f7 |
| conoscenza-addendum.json | 94de7e08e8e80273307d46a28887fb882ed726d384db3fa19d119b499e0ac212 |
| fonti.json | 86860d2269b8475f400da3a882440ed651d99a2c2ff956a353d4312fe77a9ecc |

La baseline conserva 4.920 requisiti e 14.521 criteri tracciati. Restano aperti 25 assi, sette famiglie e 19 criteri Owner. Le chiusure scientifiche restano a zero. Il prossimo passaggio richiede criteri di incertezza e accettazione congelati, riferimenti calibrati indipendenti e un protocollo nativo ammesso.
