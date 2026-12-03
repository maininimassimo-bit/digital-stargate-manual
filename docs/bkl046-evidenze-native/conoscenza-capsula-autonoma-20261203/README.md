# BKL-046 — capsula offline dei 708 originali storici

La capsula riunisce 672 contenuti originali Git e 36 originali conservati nello ZIP residuo. I blob Git sono stati acquisiti in un archivio bare separato al commit indicato, con confronto tra percorso, identità del blob, dimensione e SHA-256. I contenuti dello ZIP residuo hanno superato gli stessi controlli su dimensione e impronte.

La capsula contiene l’inventario fissato e un manifesto per ordinale con nome del membro, dimensione, SHA-256 e identificativo Git. Il verificatore offline ha riletto integralmente tutti i membri dalle due copie su H: e O:. La capsula si verifica senza accesso a GitHub eseguendo il comando Python qui sotto dalla sua directory.

    python -I -S -B capsula.py verify BKL046-v1146-708-originali.zip

Su GitHub sono pubblicati il verificatore e il riscontro. La capsula include i 36 originali con decisione di distribuzione ancora aperta e resta nello storage di progetto. La ricostruzione da GitHub da solo rimane parziale. Nessuna chiusura scientifica deriva da questo riscontro.
