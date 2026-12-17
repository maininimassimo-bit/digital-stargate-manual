# BKL-046 · Riproduzione ACS v67 da H: e recupero di spazio

Il verificatore storico ha riletto gli otto ZIP da H: e riprodotto byte per byte il rendiconto ACS v67, per 3.673.583.000 byte di archivi. I tre ZIP più grandi su O: sono ancora referenziati da due hard link ciascuno, alla radice e sotto BKL046-rendiconto-v67/replay-inputs. I percorsi storici restano disponibili. La sola rimozione dei nomi alla radice non libererebbe l'allocazione dei tre file.

Sono state rimosse sei copie temporanee FITS limitate alle sottocartelle archivio/fits dei due lotti ZTF recenti. Prima della rimozione, ciascuna copia è stata confrontata con il FITS di origine e con il membro dello ZIP verificato su H: e K:. Lo spazio libero rilevato su O: è salito da 1.032.617.984 a 1.081.720.832 byte, incremento di circa 46,8 MiB. L'incremento è insufficiente per usare O: come volume di acquisizione di dati voluminosi.

Per riprodurre il v67 usare verifica.py con il dossier storico, la directory di questo rapporto e un nuovo output. fonti.json contiene i percorsi H: verificati e la coppia di impronte del verificatore e del rendiconto. Nessun avvio PixInsight o modifica di checkout e gate.
