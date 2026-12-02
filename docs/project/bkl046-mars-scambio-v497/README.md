# Collaudo dello scambio NTFS per il bootstrap MARS

Lo scambio v430 e la composizione v432 sono stati esercitati su due repliche temporanee con il bootstrap v494 completo, la ricevuta v493 e le ACL v431. Sul positivo, due rinomine NTFS hanno conservato il probe e collocato il bootstrap. I 804 file e 866 descrittori sono stati verificati prima dello scambio e due volte dopo. In entrambi i casi, una seconda apertura del lock ha restituito Win32 32.

Con un errore iniettato alla seconda rinomina, il probe e la ricevuta sono rimasti nella posizione di custodia, il bootstrap è rimasto nella directory di staging e il modello SCM è rimasto disabilitato. La prova non ha tentato un recupero automatico.

Le rinomine e i controlli NTFS erano effettivi. Le tre modifiche SCM, la custodia canonica R4 e la pubblicazione dell’intento operativo erano rappresentate da fixture. Lo scambio di produzione richiede un chiamante che colleghi questi controlli alle risorse reali e la revisione ARB/RQ del suo piano.