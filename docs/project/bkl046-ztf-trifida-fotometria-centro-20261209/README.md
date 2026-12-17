# BKL-046 · Fotometria ZTF al centro catalografico della Trifida

Il WCS dei quattro FITS a 1800″ del 2018 con etichetta M20 esclude il centro della Trifida. Il campo storico è centrato 1,875° più lontano. I confronti delle versioni v403–v405 si riferiscono a quel campo di controllo. La nuova prova usa le pose ZTF r di campo 1324 del 9 maggio e 6 giugno 2025, entrambe verificate sul centro ICRS catalografico. [SIMBAD M20](https://simbad.cds.unistra.fr/simbad/sim-id?Ident=M20)

Per entrambe le pose si verifica l'allineamento intero fra WCS di scienza e maschera. La selezione esplorativa usa Gaia con moto proprio al 2025,4, G 14,5–17,5, nessun vicino catalogato entro 8″ e un quadrato di semilato 450″. I 55 candidati danno 31 appaiamenti prima della guardia del filtro e 18 dopo. Le due partizioni hanno 11 e 7 stelle, sufficienti alla soglia 5+5 del confronto per singola coppia.

| Metà di verifica | P90 forma, senza filtro → empirico (arcsec²) | P90 flusso r3 | P90 flusso r7 |
| --- | ---: | ---: | ---: |
| 7 stelle | 0,669 → 0,101 | 2,681% → 2,545% | 2,089% → 2,312% |
| 11 stelle | 0,674 → 0,128 | 3,073% → 2,879% | 2,281% → 2,780% |

Il confronto usa una scala relativa di flusso per coppia e per raggio. Al centro della Trifida l'effetto sul flusso cambia verso fra raggio 3 e raggio 7 e si inverte rispetto al confronto del luglio 2018 nel campo di controllo. La ricetta nominale minimizza il residuo di forma nelle due metà. Per stabilire la trasferibilità servono altre notti sul centro corretto. Nessuna conservazione assoluta di flusso, esecuzione PixInsight o chiusura scientifica è attribuita a questo controllo.
