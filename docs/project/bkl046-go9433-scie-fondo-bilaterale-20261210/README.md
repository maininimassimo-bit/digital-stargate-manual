# BKL-046 — Sensibilità al fondo delle scie GO9433

Le due esecuzioni dai FITS su H e K coincidono byte per byte e riproducono il precedente conteggio dei quattro componenti. Due finestre con fianchi a 7 pixel restano escluse per copertura insufficiente. Nei sei confronti misurabili, sostituire la mediana con un solo fianco o interpolare tra i due ha cambiato il totale registrato da −1,003% a +0,229%. La sola interpolazione ha cambiato il totale da −0,397% a −0,010%.

I pixel a flag misti rappresentano dal 10,76% al 14,15% dei conteggi registrati nelle alternative misurate. Questo quantifica la sensibilità del conteggio nelle scie. Il rendiconto v466 aggiorna SATURATION_BLEND/1 e mantiene aperta la validazione del flusso stellare e tutti i 25 assi.
