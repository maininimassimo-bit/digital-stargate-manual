# BKL-046 | File di conoscenza e rendiconto v373

La v373 verifica 20 file da cinque commit e confronta ciascun file con le copie su H e K. Riporta anche i due documenti v372, verificati su GitHub e contro entrambe le copie dell'archivio precedente.

- **Trasferimento.** Nei campioni completi Orione supera le soglie per tutti i modelli da 1 a 8 DN. Nel Cigno, su CCD02 Q4, tutte le iniezioni rispettano le soglie di conservazione e trasferimento, mentre entrambe le varianti Huber superano il 10% di peggioramento del P90 rispetto ai minimi quadrati.
- **Copertura.** A parità di 154 celle e di conteggi per quadrante, nessuno dei sei casi Orione appaiati alla geometria M20 supera la verifica. Dodici dei diciotto casi dispersi la superano. Il risultato indica sensibilità alla disposizione delle celle e lascia da isolare la caratteristica geometrica responsabile.
- **Fondo.** La sola costante migliora il P90 in tutti i 24 confronti su ogni campo. Il piano congiunto migliora rispetto alla costante in 23 confronti su 24 in Orione, 17 nel Cigno e 20 in M20. Anche con la sola costante, quattro iniezioni su otto per ampiezza restano sotto soglia in M20 a 1 e 2 DN.
- **Accettazione.** Restano aperti il recupero del flusso su sorgenti reali, il fondo assoluto, il guadagno strumentale e la prova nativa. Il rendiconto conserva 4.920 requisiti e 14.521 criteri, con 25 assi aperti in sette famiglie e 19 criteri finali aperti.

Per riprodurre, estrarre l'archivio e passare a consolida.py la radice del pacchetto e una directory di uscita assente. Due esecuzioni hanno prodotto gli stessi byte. Per ricostruire le fonti pubblicate, fonti-github.py riceve una nuova cartella di destinazione e le radici di custodia H e K.
