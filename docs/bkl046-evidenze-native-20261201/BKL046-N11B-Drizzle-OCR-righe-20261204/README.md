# BKL-046 N11B · Suddivisione in righe e verifica con nuovi codici

Si confrontano l'OCR dell'area client intera con quello di singole righe ritagliate, usando normalizzazione binaria o in scala di grigio. Si ripiegano soltanto gli spazi riconosciuti tra le cifre, mantenendo l'esatta sequenza di 18 cifre e l'ordine dei due marker. Nei ritagli si esigono due righe riconosciute, ciascuna con un solo marker. L'algoritmo è stato verificato sulle catture note, poi congelato per due nuovi lotti WinForms con coppie derivate da binding diversi. Ogni lotto comprende sei casi validi e 24 casi con codice estraneo, mancante, invertito o duplicato.

| Metodo | Casi validi riconosciuti, 2 lotti | Casi alterati accettati, 2 lotti |
|---|---:|---:|
| Originale diretto | 2/12 | 1/48 |
| Originale ingrandito 2× | 6/12 | 1/48 |
| Area intera, tutte le righe lette e confrontate | 2/12 | 0/48 |
| Ritaglio per riga in bianco e nero | 2/12 | 0/48 |
| Ritaglio per riga in scala di grigio | 5/12 | 0/48 |

Entrambe le accettazioni errate del metodo originale riguardano il marker duplicato. L'OCR ha restituito solo due codici riconoscibili e il precedente confronto ha accettato la coppia residua. Nei nuovi lotti il ritaglio in scala di grigio ha migliorato il riconoscimento rispetto alla lettura diretta, ma ha rifiutato sette casi validi. Questo banco non dimostra l'affidabilità del canale visivo per decisioni operative. Restano necessari il registro completo custodito, la verifica della finestra originale e la qualifica Qt nella prova ammessa.

I due rapporti sui lotti nuovi sono stati replicati dai pixel archiviati con SHA-256 identici. Le catture, i ritagli e le impronte delle fixture sono conservati su H:. I testimoni sono usciti senza avviare PixInsight e con il registro R4 canonico invariato.
