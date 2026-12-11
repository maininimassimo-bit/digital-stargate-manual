# BKL-046 — Sensibilità alle stelle di verifica per Trifida ZTF

Il ricalcolo riproduce le statistiche del filtro a 1800 arcosecondi prima di applicare le omissioni del [piano congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/c399160f2aabd6b5d5312f8a20efb26e9a414604). La coppia di giugno resta sotto il minimo di supporto. Per luglio, kernel e normalizzazioni sono fissi in ogni metà.

Nella metà con 16 stelle di verifica, il filtro riduce il P90 del residuo di forma e quello del flusso a raggio 7 dopo ciascuna delle 16 omissioni. A raggio 3 il filtro peggiora il P90 di flusso in tutte le omissioni, con un aumento compreso tra 0,318 e 0,482 punti percentuali.

La metà con cinque stelle scende a quattro a ogni omissione. In questa diagnostica, forma e flusso a raggio 7 favoriscono il filtro in tutti e cinque i casi. Il segno a raggio 3 cambia in un caso su cinque. Il risultato riguarda un'unica coppia idonea e dati già osservati. Zero nuove esposizioni, prove PixInsight o chiusure scientifiche.