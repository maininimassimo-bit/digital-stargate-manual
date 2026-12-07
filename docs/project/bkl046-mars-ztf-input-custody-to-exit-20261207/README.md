# BKL-046 MARS/ZTF — custodia degli ingressi fino all'uscita

L'adattatore apre gli otto ingressi con gli handle di sola lettura, verifica dimensioni, impronte e identità, poi conserva gli handle sul processo originale. Nella replica su DSG-Shared sono stati riletti 13.766.924.000 byte. Durante la custodia tutte le riaperture in scrittura sono state respinte.

La replica usa due processi testimone. L'uscita del secondo non consente il rilascio, così come il tentativo anticipato o l'annullamento dopo il legame al primo processo. Il rilascio avviene solo dopo la verifica dell'uscita ordinaria sul medesimo handle del primo processo. Una seconda fixture con un pin errato ha rilasciato gli handle acquisiti prima dell'avvio.

Questo banco verifica file effettivi e handle Windows usando processi testimone. Il controllo live della prova era simulato. Il launcher nativo deve collegare l'adattatore all'ammissione R4 e all'handle originale di PixInsight, e passare ARB e RQ. Il registro canonico è rimasto invariato. Nessuna ammissione canonica o esecuzione PixInsight.
