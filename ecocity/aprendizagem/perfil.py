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
    ficheiro: Path | None = field(default=None, repr=False, compare=False)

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
                ficheiro=ficheiro,
            )
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return PerfilDoJogador(ficheiro=ficheiro)
