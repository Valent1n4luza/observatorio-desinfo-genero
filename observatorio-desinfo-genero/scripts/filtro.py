"""Filtro booleano simple sobre texto: AND, OR, NOT, paréntesis, "frases exactas" y comodín final *.

Ejemplos:
    (candidata OR congresswoman OR "vice president") AND NOT receta
    feminis* AND (fraude OR fraud)
Ignora mayúsculas y tildes. Términos sueltos sin operador se unen con AND.
Uso en terminal para probar:  python filtro.py "(a OR b) AND c" "texto de prueba"
"""
import re
import sys
import unicodedata


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t)


def _tokens(expr: str):
    for m in re.finditer(r'"([^"]+)"|\(|\)|[^\s()"]+', expr):
        if m.group(1) is not None:
            yield ("TERM", normalizar(m.group(1)))
        else:
            v = m.group(0)
            if v in ("(", ")"):
                yield (v, v)
            elif v.upper() in ("AND", "OR", "NOT", "Y", "O", "NO"):
                yield ({"Y": "AND", "O": "OR", "NO": "NOT"}.get(v.upper(), v.upper()), v)
            else:
                yield ("TERM", normalizar(v))


class Filtro:
    def __init__(self, expr: str):
        self.expr = expr.strip()
        self.toks = list(_tokens(self.expr))
        self.i = 0
        self.arbol = self._or() if self.toks else None
        if self.i != len(self.toks):
            raise ValueError(f"Filtro mal formado cerca de: {self.toks[self.i:]}")

    def _ver(self):
        return self.toks[self.i][0] if self.i < len(self.toks) else None

    def _or(self):
        n = self._and()
        while self._ver() == "OR":
            self.i += 1
            n = ("OR", n, self._and())
        return n

    def _and(self):
        n = self._not()
        while self._ver() in ("AND", "TERM", "(", "NOT"):
            if self._ver() == "AND":
                self.i += 1
            n = ("AND", n, self._not())
        return n

    def _not(self):
        if self._ver() == "NOT":
            self.i += 1
            return ("NOT", self._not())
        return self._atom()

    def _atom(self):
        t = self._ver()
        if t == "(":
            self.i += 1
            n = self._or()
            if self._ver() != ")":
                raise ValueError("Falta cerrar paréntesis")
            self.i += 1
            return n
        if t == "TERM":
            v = self.toks[self.i][1]
            self.i += 1
            return ("TERM", v)
        raise ValueError(f"Se esperaba un término en la posición {self.i}")

    def evaluar(self, texto: str) -> tuple[bool, list[str]]:
        """Devuelve (cumple, términos encontrados)."""
        if self.arbol is None:
            return True, []
        t = " " + normalizar(texto) + " "
        hallados = []

        def ev(n):
            op = n[0]
            if op == "TERM":
                term = n[1]
                if term.endswith("*"):
                    ok = re.search(r"(?<![a-z0-9])" + re.escape(term[:-1]), t) is not None
                else:
                    ok = re.search(r"(?<![a-z0-9#])#?" + re.escape(term) + r"(?![a-z0-9])", t) is not None
                if ok:
                    hallados.append(term)
                return ok
            if op == "NOT":
                return not ev(n[1])
            if op == "AND":
                return ev(n[1]) and ev(n[2])
            return ev(n[1]) or ev(n[2])

        return ev(self.arbol), sorted(set(hallados))


if __name__ == "__main__":
    f = Filtro(sys.argv[1])
    print(f.arbol)
    print(f.evaluar(sys.argv[2]))
