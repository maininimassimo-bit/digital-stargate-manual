# BKL-046 — M20, misura sullo spettro sommato

Controllo a posteriori sulla stessa esposizione DR20 15922. Si mantengono le stesse fibre tra tre larghezze e tre stimatori. Si sommano gli spettri con peso unitario, si sommano le varianze diagonali e si misura il continuo affine e il flusso di ciascuna riga sullo spettro risultante. La covarianza spettrale e tra fibre non è modellata. Si confrontano la somma delle singole misure e PM_KEL sulla stessa selezione. I risultati indipendenti provengono dall'appendice A di Sattler et al., con perimetro esatto e procedura di fit non replicati. [Sattler et al.](https://arxiv.org/html/2512.02802v1#A1)

| Supporto | Fibre | Semilarghezza | [N II]/Hα dopo somma | [N II]/Hα somma delle misure | [N II]/Hα PM_KEL |
| --- | ---: | ---: | ---: | ---: | ---: |
| Puntamento DR20 | 1.620 | 2 Å | 0,40166 | 0,40171 | 0,40717 |
| Puntamento DR20 | 1.620 | 2,5 Å | 0,39316 | 0,39323 | 0,40717 |
| Puntamento DR20 | 1.620 | 3 Å | 0,39166 | 0,39175 | 0,40717 |
| Quadrato centrato 15′ | 620 | 2,5 Å | 0,38633 | 0,38637 | 0,40370 |

Per [N II]/Hα, cambiare l'ordine tra misura e somma incide di meno di 0,0001 su entrambe le selezioni, mentre larghezza e area producono scarti maggiori. Sul puntamento DR20, Hα/Hβ sullo spettro sommato varia da 3,972 a 4,028 contro 3,973 nel risultato indipendente. La concordanza di un rapporto non qualifica la calibrazione assoluta. Zero prove native e zero chiusure scientifiche.