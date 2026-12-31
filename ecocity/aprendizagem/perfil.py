"""O progresso do jogador, guardado entre partidas. Não tem nome nem data."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

FICHEIRO = Path(__file__).resolve().parents[2] / "perfis" / "jogador.json"


@dataclass
class PerfilDoJogador:
    desafio: float | None = None  # ``None`` antes da primeira partida
    estrelas: int = 0
    partidas: int = 0  # as que chegaram ao fim
    vitorias: int = 0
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
            return PerfilDoJogador(desafio, *contas, ficheiro=ficheiro)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return PerfilDoJogador(ficheiro=ficheiro)
