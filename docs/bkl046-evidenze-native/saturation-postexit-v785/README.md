# BKL-046 — Custodia a processo terminato per CAL-9560

Due archiviazioni della stessa replica numerica producono lo stesso ZIP. Il verificatore rilegge l’identità della richiesta dai record separati, controlla il sigillo del rapporto e verifica i tre membri dell’archivio. Il controllo respinge prenotazione estranea, destinazione già esistente, sigillo mancante, rapporto alterato e prodotto imprevisto.

La firma terminale è stata provata con un contesto sintetico. Il verificatore respinge la combinazione tra la cattura grafica reale v782 e il deposito numerico reale v784, perché appartengono a processi e prenotazioni distinti. Il verificatore respinge inoltre marcatore duplicato, handle difforme, registro alterato e ordine temporale impossibile. L’archivio numerico di prova è su H: fisico. La prova non attesta un’uscita PixInsight e non autorizza il rilascio del registro canonico.
