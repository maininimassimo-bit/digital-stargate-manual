# M8 · Effetto della PSF VPHAS+ sul segnale diffuso

I kernel dei sei CCD derivano dalla media delle misure nelle due metà stellari. Per ciascun CCD, ogni banda VPHAS+ è portata verso la più larga delle tre PSF di addestramento. Una maschera comune richiede confidenza almeno 90 e valori finiti nell'intero quadrato del kernel più ampio. Dei 35 732 centri appaiati con qualità almeno 90 ne restano 35 302 nelle tre bande. Il confronto del diffuso usa gli stessi campioni, celle e pixel SHASSA per immagini native e convolute e conserva le sei visite ZTF.

| Campo SHASSA | Notti valide per anno | Pixel | NB659/ZTF 2018 nativo → convoluto | NB659/ZTF 2019 nativo → convoluto |
| --- | ---: | ---: | ---: | ---: |
| 119 | almeno 1 | 126 | −0,112 → +0,015 | −0,116 → +0,006 |
| 119 | almeno 2 | 103 | +0,249 → +0,289 | +0,250 → +0,287 |
| 153 | almeno 1 | 130 | −0,026 → +0,024 | −0,028 → +0,022 |
| 153 | almeno 2 | 100 | +0,263 → +0,304 | +0,251 → +0,291 |

Sono correlazioni di rango dopo rimozione di un piano e del continuo r+i, con offset additivi stimati per anno e quadrante escluso. Il taglio al supporto comune sposta già il risultato nativo rispetto al precedente campione. Sullo stesso supporto, la correzione relativa della PSF cambia segno nei pannelli con almeno una visita, dove le stime convolute sono vicine a zero. La concordanza ZTF 2018–2019 resta 0,994–0,998, arrotondata, dopo la convoluzione VPHAS+. I due campi SHASSA rappresentano lo stesso cielo. Il massimo di 130 pixel resta sotto il riferimento di 250 usato su M20. I kernel omogeneizzano VPHAS+ per CCD. La corrispondenza assoluta a 4″ con ZTF e la calibrazione del diffuso restano aperte.

Per riprodurre, eseguire `applica-kernel.py <FITS-VPHAS> <rapporto> <tabella-NPZ>` e `confronta-supporto.py <FITS-ZTF> <cartella-rapporto> 9b358a16447acdcbfa92278b725d4798627fc22be47aac283d90fdf0f416b107 <confronto>` in una cartella con percorsi di uscita nuovi. I due lanci hanno restituito gli stessi byte. Nessuna prova PixInsight.
