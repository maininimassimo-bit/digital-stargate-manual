# API-probe R4 · Descrittori congelati con il permesso prima degli effetti

Su DSG-Shared, il compositore verifica i due descrittori precedenti e innesta i tre moduli fissati per SHA-256. Aggiunge i due moduli Python al manifest, ricalcola l'impronta della factory modificata, del manifest delle sorgenti e del bootstrap e genera due nuove operazioni. Verifica che il piano scientifico mantenga l'impronta precedente.

Con le stesse ricevute effimere, due composizioni hanno prodotto gli stessi 52 file. I due descrittori contengono 80 voci ciascuno e il manifest Python contiene 32 moduli. Il verificatore Node ha riletto contenuti, impronte e dimensioni, caricato il launcher persistente, verificato il legame con la coppia di revisioni di prova e confermato il rifiuto dell'ingresso protetto senza attestazione di produzione. Non ha avviato il padre o richiesto l'ammissione. [Innesto nel padre originale](../bkl046-api-probe-r4-effects-permit-factory-overlay-20261208/README.md)

L'archivio H/K conserva anche un esempio esatto dei due descrittori, delle sorgenti e del CURRENT assemblato in replica. Le ricevute contenute nell'esempio sono esclusivamente di prova. Il rapporto pubblicato conserva l'esito strutturale e non le firme effimere. Per il soggetto operativo serviranno CURRENT e ricevute autentiche, la composizione definitiva, il collaudo del padre integrato e il riesame delle revisioni. PixInsight è rimasto chiuso.

Ripetere su DSG-Shared con gli ingressi locali del compositore e Node. L'argomento opzionale è una directory assente nella directory del banco, in cui conservare l'esempio della nuova replica.

    node collauda.cjs
