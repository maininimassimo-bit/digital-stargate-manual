# BKL-051 F06 · Ricalcolo della covarianza dai pixel XISF

Dopo la verifica dei 32 originali e del loro collegamento a tempo, dose e ruolo, il controllo rilegge il blocco UInt16 e controlla ancora l'impronta integrale. Usa il rapporto esatto delle somme dei frame per la scala dei flat e scala uno per i dark. Applica la differenza, rimuove le componenti additive di riga e colonna e sottrae il termine atteso dalla proiezione di rumore IID, come nel controllo storico del 16 settembre.

Il report conserva i tre valori a ritardo fissato, la varianza, i conteggi ai limiti UInt16 e la concordanza di ciascun valore puntuale con l'intervallo dichiarato. Le coppie prive di una risposta autorizzata restano descrittive. I valori puntuali sono calcolati in binary64 e non sostituiscono gli intervalli di incertezza.

Due esecuzioni sui 32 XISF sintetici hanno impronte identiche. Le sei misure con pixel variabili coincidono con un calcolo razionale indipendente entro 10⁻¹² ADU². Il test rileva intervalli discordanti costruiti apposta e respinge un payload alterato. Resta da applicare il controllo alle acquisizioni fisiche con il legame al monitor e al registro della camera autenticati.
