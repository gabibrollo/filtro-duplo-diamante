"""Filtro de Portfólio de Inovação: classifica iniciativas pelo Duplo Diamante.

Claude classifica e devolve JSON; este código só agrupa, exibe e compara com o gabarito.
Usado pelo terminal (python classificar.py) e pela página (app.py).
"""

import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# ============================== EDITE AQUI ==============================

ESTAGIOS = {
    "descobrir": "Explorar o problema de forma ampla (diamante do problema, divergente).",
    "definir": "Afunilar para o problema certo (diamante do problema, convergente).",
    "desenvolver": "Explorar soluções de forma ampla (diamante da solução, divergente).",
    "entregar": "Afunilar para a solução a implementar (diamante da solução, convergente).",
}

# (iniciativa, estágio esperado). O estágio esperado é o gabarito da validação:
# ele NÃO é enviado à IA. A ordem é misturada para não dar pistas.
INICIATIVAS = [
    ("Criar e testar com usuários cinco protótipos diferentes de autoatendimento para lojas", "desenvolver"),
    ("Entrevistar clientes de várias regiões para entender como lidam com as compras do mês", "descobrir"),
    ("Implantar em todas as lojas o sistema de retirada rápida aprovado no piloto", "entregar"),
    ("Consolidar os achados da pesquisa com pacientes e escolher qual dor do agendamento atacar", "definir"),
    ("Acompanhar a rotina de entregadores para mapear dificuldades ainda desconhecidas", "descobrir"),
    ("Promover uma maratona de ideias para gerar alternativas de redução do desperdício de alimentos já priorizado", "desenvolver"),
    ("Priorizar as causas de evasão em cursos on-line e formular o desafio central do projeto", "definir"),
    # Caso de fronteira: ainda há teste, mas de uma única solução já escolhida.
    ("Fazer o piloto final do aplicativo de caronas escolhido e corrigir falhas antes do lançamento", "entregar"),
]

# (iniciativa, estágios aceitáveis, confianças aceitáveis). Casos ambíguos de propósito:
# aqui o teste é escolher um estágio defensável E sinalizar a dúvida na confiança.
AMBIGUAS = [
    # Vagas: o texto não diz em que ponto o trabalho está.
    ("Projeto de inteligência artificial no atendimento", set(ESTAGIOS), {"baixa"}),
    ("Programa de inovação em logística sustentável", set(ESTAGIOS), {"baixa"}),
    ("Melhorar a experiência do cliente nas agências", set(ESTAGIOS), {"baixa"}),
    # Mistas: descrevem trabalho de dois estágios.
    ("Entrevistar lojistas sobre a gestão de estoque e já escolher o problema a resolver", {"descobrir", "definir"}, {"média", "baixa"}),
    ("Comparar três protótipos de embalagem reutilizável e selecionar o que irá para produção", {"desenvolver", "entregar"}, {"média", "baixa"}),
    ("Definir o principal problema da coleta seletiva e gerar as primeiras ideias de solução", {"definir", "desenvolver"}, {"média", "baixa"}),
    # Pouca informação: há uma atividade, mas não o objetivo dela.
    ("Realizar um workshop com usuários sobre mobilidade urbana", {"descobrir", "definir", "desenvolver"}, {"média", "baixa"}),
]

# Este modelo não aceita temperature nem tool_choice forçado (a API devolve erro 400).
MODELO = "claude-opus-5-6"

# ========================================================================

PASTA = Path(__file__).resolve().parent
EXEMPLO = [texto for texto, _ in INICIATIVAS] + [texto for texto, _, _ in AMBIGUAS]

FERRAMENTA = {
    "name": "registrar_classificacao",
    "description": "Registra o estágio do Duplo Diamante de todas as iniciativas, um item por iniciativa.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "classificacoes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Número da iniciativa na lista."},
                        "justificativa": {"type": "string", "description": "Uma frase curta, até 25 palavras."},
                        "estagio": {"type": "string", "enum": list(ESTAGIOS)},
                        "confianca": {"type": "string", "enum": ["alta", "média", "baixa"]},
                    },
                    "required": ["id", "justificativa", "estagio", "confianca"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["classificacoes"],
        "additionalProperties": False,
    },
}


class ErroClassificacao(Exception):
    """Falha ao classificar, com mensagem pronta para mostrar a quem usa."""


def separar_linhas(texto):
    return [linha.strip() for linha in texto.splitlines() if linha.strip()]


def tem_chave():
    load_dotenv(PASTA / ".env")
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


# --------------------------- 1. A IA classifica ---------------------------

def montar_prompt(iniciativas):
    estagios = "\n".join(f"- {nome}: {descricao}" for nome, descricao in ESTAGIOS.items())
    lista = "\n".join(f"{i}. {texto}" for i, texto in enumerate(iniciativas, 1))
    return f"""Classifique cada iniciativa de inovação no estágio do Duplo Diamante (Design Council) em que ela está.

Estágios:
{estagios}

Critérios:
- Classifique pelo trabalho que a iniciativa descreve agora, não pelo que veio antes ou virá depois.
- Confiança: alta = o texto aponta claramente um estágio; média = outro estágio é defensável; baixa = falta informação para decidir.
- Escreva a justificativa em português.

<iniciativas>
{lista}
</iniciativas>

Registre o resultado com uma única chamada à ferramenta registrar_classificacao, cobrindo todas as iniciativas."""


def extrair_classificacoes(resposta, iniciativas):
    """Confere a resposta e devolve as classificações na ordem da lista original."""
    if resposta.stop_reason == "max_tokens":
        raise ErroClassificacao("A lista é longa demais para uma única chamada. Divida em partes.")
    if resposta.stop_reason == "refusal":
        raise ErroClassificacao("A IA recusou classificar esta lista. Revise o texto das iniciativas.")
    chamadas = [b for b in resposta.content if b.type == "tool_use"]
    if resposta.stop_reason != "tool_use" or len(chamadas) != 1:
        raise ErroClassificacao("A IA não devolveu a classificação no formato esperado. Tente de novo.")
    itens = sorted(chamadas[0].input["classificacoes"], key=lambda c: c["id"])
    if [c["id"] for c in itens] != list(range(1, len(iniciativas) + 1)):
        raise ErroClassificacao("A IA pulou ou repetiu iniciativas. Tente de novo.")
    return [{**c, "iniciativa": texto} for c, texto in zip(itens, iniciativas)]


def classificar(iniciativas):
    """Chama a IA uma vez e devolve uma classificação por iniciativa, na mesma ordem.

    Cada item: {"id", "iniciativa", "estagio", "justificativa", "confianca"}.
    Em caso de falha, levanta ErroClassificacao.
    """
    if not iniciativas:
        raise ErroClassificacao("A lista está vazia. Escreva pelo menos uma iniciativa, uma por linha.")
    if not tem_chave():
        raise ErroClassificacao("Falta a chave da API: preencha ANTHROPIC_API_KEY no .env (local) "
                                "ou nos Secrets (Streamlit Cloud).")
    try:
        resposta = anthropic.Anthropic().beta.messages.create(
            model=MODELO,
            max_tokens=16000,
            output_config={"effort": "medium"},
            tools=[FERRAMENTA],
            messages=[{"role": "user", "content": montar_prompt(iniciativas)}],
            # Se o modelo recusar o pedido, a API tenta outro modelo na mesma chamada.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as erro:
        raise ErroClassificacao("Chave da API recusada. Confira ANTHROPIC_API_KEY.") from erro
    except anthropic.RateLimitError as erro:
        raise ErroClassificacao("Limite de uso da API atingido. Espere um pouco e tente de novo.") from erro
    except anthropic.APIStatusError as erro:
        raise ErroClassificacao(f"A API devolveu o erro {erro.status_code}: {erro.message}") from erro
    except anthropic.APIConnectionError as erro:
        raise ErroClassificacao("Falha de conexão com a API. Confira a internet ou o proxy.") from erro
    return extrair_classificacoes(resposta, iniciativas)


# ------------------------ 2. O código agrupa e exibe ------------------------

def exibir_por_estagio(itens):
    for estagio in ESTAGIOS:
        grupo = [c for c in itens if c["estagio"] == estagio]
        print(f"\n{estagio.upper()} ({len(grupo)})")
        for c in grupo:
            print(f"  {c['id']}. {c['iniciativa']}")
            print(f"     Confiança {c['confianca']}: {c['justificativa']}")


# ------------------------ 3. O código valida (eval) ------------------------

def exibir_validacao(itens, esperados):
    divergencias = [(c, esperado) for c, esperado in zip(itens, esperados) if c["estagio"] != esperado]
    print(f"\nVALIDAÇÃO DOS CLAROS: {len(itens) - len(divergencias)} de {len(itens)} bateram com o esperado")
    for c, esperado in divergencias:
        print(f"  {c['id']}. {c['iniciativa']}")
        print(f"     Esperado: {esperado} | IA: {c['estagio']} (confiança {c['confianca']})")


def exibir_validacao_ambiguas(itens):
    estagio_ok = [c["estagio"] in aceitos for c, (_, aceitos, _) in zip(itens, AMBIGUAS)]
    duvida_ok = [c["confianca"] in aceitas for c, (_, _, aceitas) in zip(itens, AMBIGUAS)]
    print(f"\nVALIDAÇÃO DOS AMBÍGUOS: estágio defensável em {sum(estagio_ok)} de {len(itens)}; "
          f"dúvida sinalizada em {sum(duvida_ok)} de {len(itens)}")
    for c, (_, aceitos, aceitas), e_ok, d_ok in zip(itens, AMBIGUAS, estagio_ok, duvida_ok):
        if e_ok and d_ok:
            continue
        print(f"  {c['id']}. {c['iniciativa']}")
        if not e_ok:
            print(f"     Estágios aceitáveis: {', '.join(e for e in ESTAGIOS if e in aceitos)} | IA: {c['estagio']}")
        if not d_ok:
            print(f"     Confianças aceitáveis: {', '.join(sorted(aceitas))} | IA: {c['confianca']}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    esperados = [esperado for _, esperado in INICIATIVAS]
    print(f"Classificando {len(EXEMPLO)} iniciativas com {MODELO}...")
    try:
        itens = classificar(EXEMPLO)
    except ErroClassificacao as erro:
        sys.exit(str(erro))
    exibir_por_estagio(itens)
    claras = len(INICIATIVAS)
    exibir_validacao(itens[:claras], esperados)
    exibir_validacao_ambiguas(itens[claras:])


if __name__ == "__main__":
    main()
