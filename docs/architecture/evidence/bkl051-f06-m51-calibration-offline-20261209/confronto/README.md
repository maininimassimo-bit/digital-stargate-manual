# Confronto offline F06 contro il riferimento intero M51

Sono stati eseguiti i due moduli statistici JavaScript congelati sui dieci flat UInt16, fuori da PixInsight. Il confronto usa le tolleranze del verificatore F06 già congelato e i momenti interi ricostruiti indipendentemente dagli allegati XISF.

Tutti gli 800 valori delle cinque coppie e delle 50 regioni concordano entro tolleranza. Il massimo errore assoluto in unità normalizzate è 1,08 × 10⁻¹⁹. Il controllo respinge anche una varianza alterata. I due replay producono rapporti identici.

Il calcolo JavaScript non verifica il caricamento dei pixel da PixInsight, la mappatura PJSR, la calibrazione del detector o l'accettazione scientifica. Il confronto nativo resta da eseguire dopo l'ammissione del coordinatore.

Replicare con esegui.cjs sul materiale F06 M51 congelato, passando il riscontro dell'oracolo intero. Passare poi tale riscontro, le statistiche JavaScript e lo stage F06 al programma confronta.py.
