'''B12. Modello offline, nessun accesso alla rete o al sistema del router.'''
from dataclasses import dataclass

@dataclass
class Monitor:
    guasto: int = 0
    modem: bool = False
    riavvio: bool = False

    def minuto(self, wan, lte, entrambe, stabile=True, presidio=False, completo=True):
        # Ogni tupla rappresenta risposte di tre destinazioni su una sola linea.
        if not completo or not stabile or len(wan) != 3 or len(lte) != 3:
            self.guasto = 0
            return "sospendi"
        if any(wan) or any(lte):
            self.guasto = 0
            return "nessuna azione" if max(sum(wan), sum(lte)) >= 2 else "degrado"
        if not entrambe:
            self.guasto = 0
            return "attendi SIM"
        self.guasto += 1
        if self.guasto >= 5 and not self.modem:
            self.modem = True
            return "proposta modem"
        if self.guasto >= 15:
            if presidio and not self.riavvio:
                self.riavvio = True
                return "proposta router"
            return "blocco"
        return "osserva"

def prova():
    no, si = (0,0,0), (1,1,1)
    casi = [
        ("sano", si, si, {}, "nessuna azione"),
        ("singolo host KO", (0,1,1), no, {}, "nessuna azione"),
        ("solo LTE", no, si, {}, "nessuna azione"),
        ("solo WAN", si, no, {}, "nessuna azione"),
        ("risposta parziale", (1,0,0), no, {}, "degrado"),
        ("dati mancanti", no, no, dict(completo=False), "sospendi"),
        ("transizione", no, no, dict(stabile=False), "sospendi"),
        ("seconda SIM pendente", no, no, dict(entrambe=False), "attendi SIM"),
    ]
    for nome, a, b, opzioni, atteso in casi:
        m = Monitor()
        opzioni.setdefault("entrambe", True)
        assert all(m.minuto(a,b,**opzioni) == atteso for _ in range(90)), nome
        print(nome, "OK")
    for presidio in (False, True):
        m = Monitor()
        esiti = [m.minuto(no,no,True,presidio=presidio) for _ in range(90)]
        assert esiti[4] == "proposta modem" and esiti.count("proposta modem") == 1
        assert esiti.count("proposta router") == int(presidio)
        assert esiti[14] == ("proposta router" if presidio else "blocco")
        assert esiti[-1] == "blocco"
        print("guasto persistente, presidio", presidio, "OK")
    m = Monitor()
    for _ in range(30):
        for _ in range(4):
            assert m.minuto(no,no,True) == "osserva"
        assert m.minuto(si,no,True) == "nessuna azione"
    print("guasto intermittente OK")
    m = Monitor()
    for _ in range(5):
        m.minuto(no,no,True)
    assert m.minuto(no,si,True) == "nessuna azione"
    assert m.guasto == 0 and m.modem and not m.riavvio
    print("recupero dopo proposta modem OK")

if __name__ == "__main__":
    prova()
