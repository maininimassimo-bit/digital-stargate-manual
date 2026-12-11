# BKL‑051 · Descrittori del launcher e dell’esecuzione M51

Il compilatore verifica il mandato F06 e le firme del coordinatore comune, estrae l’istruzione Python dal bootstrap fissato e scrive i due descrittori in una cartella nuova sul volume O:. Li rilegge con i parser effettivi del launcher e verifica che la cartella di esecuzione sia vuota. Prima della scrittura in produzione verifica anche il pacchetto R4 installato, il valore `RegistryIdentity` in sola lettura e l’identità del registro persistente dei mandati.

La prova usa uno stage Python isolato, i moduli Node verificati su O: e chiavi effimere. Entrambi i parser accettano i descrittori da 240 secondi. Il piano alterato e il soggetto comune errato sono respinti prima di creare una cartella di esecuzione. La prova non avvia il launcher, non accede al registro canonico e non chiede l’ammissione R4.
