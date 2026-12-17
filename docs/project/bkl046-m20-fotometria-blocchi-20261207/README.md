# BKL-046 · Incertezza a blocchi del confronto M20 fra 2018 e 2019

Il programma riproduce il risultato fotometrico dai FITS ed estrae i residui dei 250 pixel SHASSA nei quadranti riservati. Ripete il ricampionamento appaiato su griglie da 4, 8 e 12 pixel di lato, con quattro origini ciascuna e 1.024 repliche per griglia valida. Una griglia da 12 pixel ha quattro blocchi, meno dei sei richiesti, ed è registrata come supporto insufficiente. Le altre undici hanno 6–35 blocchi. Il rapporto conserva anche le omissioni di un intero blocco.

Dopo il modello piano+r+i e gli offset relativi stimati nell'anno, gli estremi degli intervalli percentili della correlazione ZTF 2018–2019 vanno da +0,9635 a +0,9932 fra le griglie utilizzabili. Per NB659–ZTF gli intervalli restano sotto zero in nove griglie su undici in entrambi gli anni. Due origini dei blocchi più grandi includono zero. Tutti gli intervalli della differenza di correlazione NB659–ZTF fra 2019 e 2018 includono zero.

Gli intervalli sono condizionati ai residui già stimati, alla geometria e al campo. Il ricampionamento non ristima gli offset o il continuo e non misura l'incertezza fra campi indipendenti. Nessuna prova PixInsight o chiusura scientifica.

Riproduzione completa con `valuta.py <radice-fonti> <scratch> <FITS-VPHAS> <radice-FITS-H> <rapporto>`. `replica-blocchi.py <radice-fonti> <cartella-rapporto>` verifica tutti i risultati a partire dalle righe dei residui archiviate, senza rileggere i FITS.