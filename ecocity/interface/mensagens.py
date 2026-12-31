"""As frases que a sessão diz: o que fazer a seguir, o que aconteceu e como acabou."""

from typing import TYPE_CHECKING

from ecocity.interface.demonstracao import Demonstracao
from ecocity.interface.fichas import DEMOLIR, HUMANO, MELHORAR, Desfecho, Quem
from ecocity.interface.nomes import AREAS
from ecocity.interface.planeamento import Planeamento
from ecocity.nucleo.accoes import Accao, Construir, Demolir, Melhorar
from ecocity.nucleo.estado import Estado
from ecocity.nucleo.eventos import activos, anunciados
from ecocity.nucleo.mapa import Casa
from ecocity.nucleo.simulacao import FIM_DOS_TURNOS

if TYPE_CHECKING:
    from ecocity.interface.sessao import Sessao


def avisos_de_eventos(sessao: "Sessao") -> list[str]:
    """O que está a acontecer e o que já foi anunciado."""
    if sessao.acabou:
        return []
    estado, tipos = sessao.estado, sessao.regras.eventos
    fins = {e.tipo: e.fim for e in estado.eventos if e.activo(estado.turno)}
    agora = [f"{t.nome}, até ao turno {fins[t.id]}: {t.texto}" for t in activos(estado)]
    depois = [
        f"No próximo turno: {tipos[e.tipo].nome}. {tipos[e.tipo].texto}" for e in anunciados(estado)
    ]
    return agora + depois


def mensagem(sessao: "Sessao") -> str:
    """Diz sempre ao jogador o que pode fazer a seguir."""
    if sessao.aviso:
        return sessao.aviso
    if sessao.a_rever:
        turno = sessao.vista.turno
        return f"A rever o turno {turno}: o mapa mostra a cidade antes desta jogada."
    if sessao.demo:
        return _mensagem_da_demo(sessao, sessao.demo)
    if sessao.acabou:
        return "A partida acabou."
    if not sessao.vez_do_humano:
        return f"Agora joga {sessao.nomes.outro}…"
    if sessao.planeamento:
        return _mensagem_do_plano(sessao, sessao.planeamento)
    if sessao.escolha == DEMOLIR:
        return "Clica num edifício teu para o demolir. Botão direito cancela."
    if sessao.escolha == MELHORAR:
        return "Clica num edifício teu em destaque para o melhorar. Botão direito cancela."
    if sessao.escolha:
        nome = sessao.regras.edificios[sessao.escolha].nome
        return f"{nome}: clica numa casa em destaque. Botão direito cancela."
    if sessao.saida:
        casa, abertas = sessao.saida
        nome = sessao.estado.dados(casa).nome
        livres = "1 casa" if abertas == 1 else f"{abertas} casas"
        return f"Rua tapada: não há onde construir. Demolir {nome} em {casa} abre {livres}."
    if sessao.novidade:
        return f"{sessao.novidade} É a tua vez."
    return "É a tua vez. Escolhe um edifício em baixo, ou poupa."


def _mensagem_da_demo(sessao: "Sessao", demo: Demonstracao) -> str:
    if sessao.acabou:
        return "A partida acabou. As setas do teclado mostram as decisões tomadas."
    if demo.em_pausa:
        return "Em pausa. Espaço continua. As setas mostram as decisões, e a direita joga."
    return f"Agora joga: {sessao.nomes.titulos[sessao.estado.jogador]}."


def _mensagem_do_plano(sessao: "Sessao", plano: Planeamento) -> str:
    if not plano.tipos:
        return f"Plano: escolhe até {plano.opcoes['max_edificios']} edifícios em baixo."
    if plano.casas:
        return "Clica numa casa numerada para construir. Botão direito tira o último."
    if plano.proposta.resposta.desistiu:
        return f"Desisti ao fim de {plano.proposta.resposta.nos} tentativas."
    return "Não cabem todos. O painel diz o que podes mudar. Botão direito tira o último."


def quem_saiu(sessao: "Sessao", antes: Estado, depois: Estado) -> str:
    ficaram = {c.numero for c in depois.cidades[HUMANO].moradores}
    sairam = [c for c in antes.cidades[HUMANO].moradores if c.numero not in ficaram]
    if not sairam:
        return ""
    nomes = [
        f"{sessao.nome(Quem(HUMANO, c.numero))} ({sessao.regras.perfis[c.perfil].nome.lower()})"
        for c in sairam[:2]
    ]
    lista = ", ".join(nomes) + (f" e mais {len(sairam) - 2}" if len(sairam) > 2 else "")
    # Durante a tua jogada só sai quem perdeu a habitação; no fim do turno, quem vive mal.
    motivo = "por ficar sem habitação" if antes.jogador == HUMANO else "por viver mal"
    return f"{'Saiu' if len(sairam) == 1 else 'Saíram'} {motivo}: {lista}."


def desfecho(sessao: "Sessao") -> Desfecho | None:
    resultado = sessao.estado.resultado
    if resultado is None:
        return None
    nomes = ("Ganhaste!", "Ganhou o rival")
    cidades = ("A tua cidade", "O rival")
    if sessao.demo:
        nomes = tuple(f"Ganhou a {t[0].lower()}{t[1:]}" for t in sessao.nomes.titulos)
        cidades = ("A cidade 1", "A cidade 2")
    titulo = "Empate" if resultado.vencedor is None else nomes[resultado.vencedor]
    limite = sessao.regras["economia"]["turnos_falencia"]
    if sessao.estado.rio <= 0:
        return Desfecho("Perderam as duas cidades", "A poluição matou o rio que partilhavam.")
    if any(c.turnos_negativos >= limite for c in sessao.estado.cidades):
        if resultado.vencedor is None:
            titulo, quem = "Ninguém ganhou", "As duas cidades foram à falência"
        else:
            quem = f"{cidades[1 - resultado.vencedor]} foi à falência"
        texto = f"{quem}: {limite} turnos seguidos com saldo negativo."
        return _desfecho_do_nivel(sessao, titulo, texto)
    return _desfecho_do_nivel(sessao, titulo, "Fim dos turnos: ganha a cidade com o maior IDS.")


def _desfecho_do_nivel(sessao: "Sessao", titulo: str, texto: str) -> Desfecho:
    """Num nível, diz se se passou e o que ele queria ensinar."""
    nivel = sessao.nivel
    if nivel is None:
        return Desfecho(titulo, texto)
    venceu = sessao.estado.resultado.vencedor == HUMANO
    if sessao.passou:
        titulo = "Salvaram o rio!" if nivel.equipa else f"{nivel.nome}: passaste!"
        texto = "Vocês cumpriram" if nivel.equipa else "Venceste e cumpriste"
        texto += " o objectivo."
    elif nivel.equipa:
        titulo = "Ainda não foi desta"
        if sessao.estado.resultado.motivo == FIM_DOS_TURNOS:
            texto = "A equipa não chegou ao objectivo. Conta a cidade mais fraca."
    elif venceu:
        titulo, texto = "Quase!", "Venceste, mas falta cumprir o objectivo do nível."
    elif all(m.cumprida for m in sessao.objectivo):
        texto = "Cumpriste o objectivo, mas o rival acabou com um IDS maior."
    return Desfecho(titulo, texto, nivel.licao)


def porque_indisponivel(sessao: "Sessao", escolha: str) -> str:
    if escolha == DEMOLIR:
        return "Ainda não tens edifícios para demolir."
    saldo = sessao.estado.cidades[HUMANO].saldo
    if escolha == MELHORAR:
        por_melhorar = [
            sessao.regras.melhorias[tipo].custo
            for casa, tipo in sessao.estado.do_jogador(HUMANO)
            if not sessao.estado.edificios[casa].melhorado and tipo in sessao.regras.melhorias
        ]
        if not por_melhorar:
            return "Não tens edifícios por melhorar."
        return f"A melhoria mais barata custa {min(por_melhorar)} moedas e só tens {saldo}."
    tipo = sessao.regras.edificios[escolha]
    if tipo.custo > saldo:
        return f"{tipo.nome} custa {tipo.custo} moedas e só tens {saldo}."
    return f"{tipo.nome}: com a estrada, não há nenhuma casa ao teu alcance."


def novidade_da_missao(sessao: "Sessao") -> str:
    """O que aconteceu à missão neste turno. Uma nova só se anuncia se nada mais houver."""
    segue = sessao.acompanhamento
    if segue.acabou_agora:
        missao, cumprida = segue.acabou_agora
        if cumprida:
            return f"Missão cumprida: {AREAS[missao.area]} a {missao.alvo}. Uma estrela!"
        return f"O prazo da missão acabou: {AREAS[missao.area]} não chegou a {missao.alvo}."
    missao = segue.missao
    nova = missao and missao.prazo - sessao.estado.turno == sessao.regras["missoes"]["turnos"]
    if nova and not sessao.novidade:
        return f"Missão nova: {AREAS[missao.area]} a {missao.alvo}."
    return ""


def descrever(sessao: "Sessao", estado: Estado, accao: Accao) -> tuple[str, Casa | None]:
    match accao:
        case Construir(tipo, casa):
            return f"Construiu {sessao.regras.edificios[tipo].nome}", casa
        case Melhorar(casa):
            melhoria = sessao.regras.melhorias[estado.edificios[casa].tipo]
            return f"Melhorou para {melhoria.nome}", casa
        case Demolir(casa):
            nome = estado.dados(casa).nome
            return f"Demoliu {nome}", casa
        case _:
            return "Poupou", None
