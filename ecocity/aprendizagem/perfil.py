"""O progresso do jogador, guardado entre partidas. Não tem nome nem data."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ecocity.configuracao import RAIZ

FICHEIRO = RAIZ / "perfis" / "jogador.json"


@dataclass
class PerfilDoJogador:
    desafio: float | None = None  # ``None`` antes da primeira partida
    estrelas: int = 0
    partidas: int = 0  # as que chegaram ao fim
    vitorias: int = 0
    niveis: list[str] = field(default_factory=list)  # os que já passou
    estilo: str | None = None  # o último de que a IA teve confiança
    som: bool = True
    volume: int = 100
    conselheiro: str = "willfredy"  # ou "estefania"
    velocidade: str = "normal"  # a do rival: "calma", "normal" ou "rapida"
    letra_grande: bool = False
    menos_movimento: bool = False
    recordes: dict[str, list] = field(default_factory=dict)  # por nível: estrelas e melhor IDS
    ficheiro: Path | None = field(default=None, repr=False, compare=False)

    def estrelas_do_nivel(self, nivel: str) -> int:
        # Quem o passou antes de haver estrelas por nível tem pelo menos uma.
        return max(self.recordes.get(nivel, [0, 0])[0], int(nivel in self.niveis))

    def melhor_ids(self, nivel: str) -> float | None:
        """O maior IDS com que passou o nível, ou ``None`` se ainda não o passou."""
        return self.recordes[nivel][1] if nivel in self.recordes else None

    def registar(self, nivel: str, estrelas: int, ids: float) -> None:
        """Guarda o melhor de sempre em cada coisa, mesmo que sejam partidas diferentes."""
        antes, melhor = self.recordes.get(nivel, [0, 0.0])
        self.recordes[nivel] = [max(antes, estrelas), round(max(melhor, ids), 1)]

    def guardar(self) -> bool:
        """Sem ``ficheiro``, só vive em memória. Um disco cheio não pode parar o jogo."""
        if self.ficheiro is None:
            return False
        dados = asdict(self)
        del dados["ficheiro"]
        try:
            self.ficheiro.parent.mkdir(exist_ok=True)
            self.ficheiro.write_text(json.dumps(dados, indent=2) + "\n", encoding="utf-8")
        except OSError:
            return False
        return True


def _preferencias(dados: dict) -> dict:
    """As opções. Uma que falte, ou que não faça sentido, fica como num perfil novo."""
    novas, boas = PerfilDoJogador(), {}
    for nome in ("volume", "conselheiro", "velocidade", "letra_grande", "menos_movimento"):
        valor, normal = dados.get(nome), getattr(novas, nome)
        boas[nome] = valor if type(valor) is type(normal) else normal
    boas["volume"] = max(0, min(100, boas["volume"]))
    return boas


def _recordes(dados) -> dict[str, list]:
    if not isinstance(dados, dict):
        return {}
    return {
        nivel: valor
        for nivel, valor in dados.items()
        if isinstance(valor, list)
        and len(valor) == 2
        and valor[0] in (0, 1, 2, 3)
        and type(valor[1]) in (int, float)
    }


def carregar_perfil(ficheiro: Path = FICHEIRO) -> PerfilDoJogador:
    """Um perfil novo se o ficheiro faltar ou estiver estragado."""
    try:
        dados = json.loads(ficheiro.read_text(encoding="utf-8"))
        desafio = dados["desafio"]
        contas = [dados[nome] for nome in ("estrelas", "partidas", "vitorias")]
        bom = desafio is None or (type(desafio) in (int, float) and 0 <= desafio <= 1)
        if bom and all(type(c) is int and c >= 0 for c in contas):
            # Os perfis antigos não têm estes três.
            niveis, estilo = dados.get("niveis", []), dados.get("estilo")
            if not isinstance(niveis, list) or not all(isinstance(n, str) for n in niveis):
                niveis = []
            return PerfilDoJogador(
                desafio,
                *contas,
                niveis=niveis,
                estilo=estilo if isinstance(estilo, str) else None,
                som=dados.get("som") is not False,
                **_preferencias(dados),
                recordes=_recordes(dados.get("recordes")),
                ficheiro=ficheiro,
            )
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return PerfilDoJogador(ficheiro=ficheiro)
