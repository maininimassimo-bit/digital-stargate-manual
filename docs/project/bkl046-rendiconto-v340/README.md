# BKL-046 · Rendiconto v340

Il rendiconto conserva 4.920 requisiti, 14.521 criteri tracciati, 19 criteri finali del titolare aperti e tutti i 25 assi aperti nelle sette famiglie scientifiche. Le evidenze integrano gli assi NOISE_FLUX/1–3. Le chiusure scientifiche restano zero.

- M20, rumore dopo propagazione. Il residuo lunare mediano è +0,551 DN² su 13 coppie, sopra l'estremo superiore condizionale di +0,407 DN². Quattro simulazioni su 512 superano il valore assoluto osservato. Ponderando le annate allo stesso modo, il residuo è +0,634 DN² e l'estremo superiore è +0,512 DN². Il risultato dipende dalla composizione temporale e il solo 2024 è condiviso dai gruppi.
- M20, controlli temporali fuori campione. Nel terzetto 2024 il contrasto luminoso rispetto alla media dei due controlli scuri è +578,67 DN. Nel terzetto 2026 il contrasto rispetto al controllo interpolato è +663,60 DN e il drift tra i due controlli scuri è +194,32 DN. Le misure si riferiscono a questi due terzetti e la causalità resta da verificare.
- ASI2600MC, trasferimento della varianza dei flat. Il lineare per parità riduce l'errore assoluto mediano dal 3,31% al 2,63% in verifica con coppia e riquadro esclusi dal fit. Migliora tutte le sette coppie rispetto alla costante. I dati appartengono a un solo livello di illuminazione.
- Consegna. La PR M20 #666 è in bozza con 181 file e sei controlli riusciti sulla revisione osservata. Il suo ambito è M20. Il riscontro SCM di DSG-Shared documenta lo stato osservato e il percorso di ammissione nativa resta da verificare.

I due JSON finali si generano con il Python della VM. L'archivio contiene le sette fonti, che si possono recuperare anche dai commit e dai percorsi registrati in fonti.json. Il programma verifica lunghezza, SHA-256 e identificatore Git di ogni fonte.

    python -I -S -B consolida.py . replica
