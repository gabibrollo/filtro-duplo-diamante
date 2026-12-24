"""Desenha o duplo diamante em HTML/SVG e lê o balanço do portfólio. Não chama a IA."""

import html

# Problema em cores quentes, solução em cores frias.
DIAMANTES = [
    ("Problema", ["descobrir", "definir"]),
    ("Solução", ["desenvolver", "entregar"]),
]
VISUAL = {
    "descobrir": {"nome": "Descobrir", "acao": "abre o problema", "cor": "#FFB000", "tinta": "#17171F"},
    "definir": {"nome": "Definir", "acao": "fecha no problema certo", "cor": "#F2643D", "tinta": "#17171F"},
    "desenvolver": {"nome": "Desenvolver", "acao": "abre as soluções", "cor": "#0A7A6C", "tinta": "#FFFFFF"},
    "entregar": {"nome": "Entregar", "acao": "fecha na solução", "cor": "#2B3FBF", "tinta": "#FFFFFF"},
}
CONFIANCA = {"alta": "alta", "média": "media", "baixa": "baixa"}  # valor -> classe CSS

ALTURA_ALVO, ALTURA_MINIMA = 620, 460


def esc(texto):
    return html.escape(str(texto), quote=True)


def agrupar(itens):
    return {estagio: [c for c in itens if c["estagio"] == estagio] for estagio in VISUAL}


# ------------------------------ Desenho ------------------------------

def calcular_forma(maior_grupo):
    """Devolve (cartões compactos?, ponta do diamante em %, altura em px).

    Os cartões ocupam 74% da largura da zona, no lado largo. A pilha precisa caber na
    altura disponível onde ela começa: ponta + (1 - ponta) * 0,26 da altura total.
    Com mais cartões, a ponta engrossa antes de o desenho crescer.
    """
    compacto = maior_grupo > 5
    pilha = 84 + max(maior_grupo, 1) * (35 if compacto else 45)
    ponta = min(max((pilha / ALTURA_ALVO - 0.26) / 0.74, 0.08), 0.5)
    altura = max(ALTURA_MINIMA, pilha / (ponta + (1 - ponta) * 0.26))
    return compacto, round(ponta * 100, 1), round(altura)


def montar_cartao(c):
    return (f'<li class="cartao {CONFIANCA[c["confianca"]]}" tabindex="0" '
            f'data-titulo="{esc(c["iniciativa"])}" data-motivo="{esc(c["justificativa"])}" '
            f'data-confianca="{esc(c["confianca"])}"><i></i><span>{esc(c["iniciativa"])}</span></li>')


def montar_zona(estagio, grupo, abre, ponta):
    v = VISUAL[estagio]
    a, b = 50 - ponta / 2, 50 + ponta / 2
    pontos = f"0,{a} 100,0 100,100 0,{b}" if abre else f"0,0 100,{a} 100,{b} 0,100"
    cartoes = "".join(map(montar_cartao, grupo)) or '<li class="vazio">Nenhuma iniciativa</li>'
    return f"""<section class="zona {'abre' if abre else 'fecha'}" style="--cor:{v['cor']};--tinta:{v['tinta']}">
<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polygon points="{pontos}"/></svg>
<div class="conteudo"><header><b>{len(grupo)}</b><h3>{v['nome']}<small>{v['acao']}</small></h3></header>
<ul>{cartoes}</ul></div></section>"""


def desenhar(itens):
    """Página HTML independente com os dois diamantes. Todo texto recebido é escapado."""
    grupos = agrupar(itens)
    compacto, ponta, altura = calcular_forma(max(map(len, grupos.values())))
    diamantes = ""
    for nome, (abre, fecha) in DIAMANTES:
        quantos = len(grupos[abre]) + len(grupos[fecha])
        diamantes += (f'<article><h2>{nome}<small>{quantos} de {len(itens)}</small></h2><div class="diamante">'
                      + montar_zona(abre, grupos[abre], True, ponta)
                      + montar_zona(fecha, grupos[fecha], False, ponta) + "</div></article>")
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS}</style></head>'
            f'<body class="{"compacto" if compacto else ""}" style="--altura:{altura}px">'
            f'<main>{diamantes}</main>{LEGENDA}<div id="dica" role="tooltip" hidden></div>'
            f"<script>{JS}</script></body></html>")


LEGENDA = """<footer>Confiança da IA:
<span class="alta"><i></i>alta</span><span class="media"><i></i>média</span><span class="baixa"><i></i>baixa, vale revisar</span>
</footer>"""

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif; color: #17171F;
       background: #fff; padding: 4px 10px 12px; }
main { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
h2 { font-size: 30px; font-weight: 700; letter-spacing: -.02em; text-align: center; margin-bottom: 14px; }
h2 small { font-size: 15px; font-weight: 400; letter-spacing: 0; color: #5c5c68; margin-left: 10px; }
.diamante { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; min-height: var(--altura); }
.zona { position: relative; display: flex; align-items: center; color: var(--tinta); min-width: 0; }
.zona svg { position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }
/* O contorno da mesma cor, com junção redonda, arredonda os cantos da forma. */
.zona polygon { fill: var(--cor); stroke: var(--cor); stroke-width: 12px; stroke-linejoin: round;
                vector-effect: non-scaling-stroke; }
.conteudo { position: relative; width: 74%; }
.abre .conteudo { margin-left: auto; padding-right: 8px; }
.fecha .conteudo { padding-left: 8px; }
header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.abre header { flex-direction: row-reverse; text-align: right; }
header b { font-size: 64px; line-height: 56px; font-weight: 800; letter-spacing: -.04em; }
h3 { font-size: 18px; line-height: 1.2; font-weight: 700; }
h3 small { display: block; font-size: 12.5px; font-weight: 400; }
ul { list-style: none; display: grid; grid-template-columns: minmax(0, 1fr); gap: 5px; }
.cartao { display: flex; align-items: center; gap: 8px; height: 40px; padding: 0 10px; border-radius: 8px;
          background: #fff; color: #17171F; font-size: 12.5px; line-height: 1.25; cursor: default;
          border: 2px solid #fff; transition: transform .12s; }
.cartao span { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.compacto .cartao { height: 30px; }
.compacto .cartao span { display: block; white-space: nowrap; text-overflow: ellipsis; }
.cartao:hover, .cartao:focus { transform: scale(1.04); outline: 2px solid #17171F; }
.cartao.baixa { border: 2px dashed var(--cor); }
.vazio { font-size: 13px; }
.abre .vazio { text-align: right; }
i { flex: none; width: 11px; height: 11px; border-radius: 50%; border: 2px solid var(--cor, #17171F); }
.alta i { background: var(--cor, #17171F); }
.media i { background: linear-gradient(90deg, var(--cor, #17171F) 50%, transparent 50%); }
footer { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px 18px; margin-top: 18px;
         font-size: 13px; color: #44444f; }
footer span { display: inline-flex; align-items: center; gap: 6px; }
#dica { position: fixed; z-index: 9; width: 300px; max-width: calc(100vw - 16px); padding: 12px 14px;
        border-radius: 10px; background: #17171F; color: #fff; font-size: 13px; line-height: 1.45;
        pointer-events: none; overflow-wrap: anywhere; }
#dica strong { display: block; margin-bottom: 6px; }
#dica em { display: block; font-style: normal; margin-top: 8px; color: #c9c9d6; }
@media (max-width: 900px) { main { grid-template-columns: 1fr; gap: 32px; } }
/* Celular: cada diamante fica em pé, abrindo para baixo e depois fechando. */
@media (max-width: 560px) {
  .diamante { grid-template-columns: 1fr; gap: 5px; min-height: 0; }
  .zona svg { display: none; }
  .zona::before { content: ""; position: absolute; inset: 0; background: var(--cor); }
  .abre { padding: 28px 0 18px; } .fecha { padding: 18px 0 72px; }
  .abre::before { clip-path: polygon(22% 0, 78% 0, 100% 84px, 100% 100%, 0 100%, 0 84px); }
  .fecha::before { clip-path: polygon(0 0, 100% 0, 100% calc(100% - 84px), 78% 100%, 22% 100%, 0 calc(100% - 84px)); }
  .zona .conteudo { width: 100%; padding: 0 16px; }
  .zona header { flex-direction: row; justify-content: center; text-align: left; }
  .vazio, .abre .vazio { text-align: center; }
}
@media (prefers-reduced-motion: reduce) { .cartao { transition: none; } }
"""

# textContent (nunca innerHTML) mantém o texto das iniciativas como dado.
JS = """
const dica = document.getElementById('dica');
function parte(tag, texto) { const e = document.createElement(tag); e.textContent = texto; return e; }
function mostrar(cartao) {
  const d = cartao.dataset;
  dica.replaceChildren(parte('strong', d.titulo), parte('div', d.motivo), parte('em', 'Confiança ' + d.confianca));
  dica.hidden = false;
  const c = cartao.getBoundingClientRect(), t = dica.getBoundingClientRect();
  const x = Math.min(Math.max(8, c.left + c.width / 2 - t.width / 2), innerWidth - t.width - 8);
  const acima = c.top - t.height - 8;
  dica.style.left = x + 'px';
  dica.style.top = (acima >= 4 ? acima : c.bottom + 8) + 'px';
}
function esconder() { dica.hidden = true; }
document.querySelectorAll('.cartao').forEach(cartao => {
  cartao.addEventListener('mouseenter', () => mostrar(cartao));
  cartao.addEventListener('focus', () => mostrar(cartao));
  cartao.addEventListener('mouseleave', esconder);
  cartao.addEventListener('blur', esconder);
});
// O Streamlit não reduz a altura do quadro quando a janela alarga; aqui ele acompanha o conteúdo.
if (window.frameElement) new ResizeObserver(() => {
  frameElement.style.height = document.body.offsetHeight + 'px';
}).observe(document.body);
"""


# ------------------------- Leitura do balanço -------------------------

def juntar(nomes):
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def ler_balanco(itens):
    """Frases sobre a distribuição, calculadas só das contagens por estágio."""
    contagem = {VISUAL[e]["nome"]: len(grupo) for e, grupo in agrupar(itens).items()}
    total = len(itens)
    if total < 4:
        return ["Há poucas iniciativas para ler o balanço. Com quatro ou mais, a leitura aparece aqui."]
    frases = []
    concentrados = [n for n, q in contagem.items() if q / total >= 0.4]
    vazios = [n for n, q in contagem.items() if q == 0]
    raros = [n for n, q in contagem.items() if 0 < q / total <= 0.15]
    if concentrados:
        frases.append("Concentração em " + juntar([f"{n} ({contagem[n]} de {total})" for n in concentrados]) + ".")
    if vazios:
        frases.append(f"Nenhuma iniciativa em {juntar(vazios)}.")
    if raros:
        frases.append(f"Pouca presença em {juntar(raros)}.")
    if not frases:
        frases.append("Portfólio distribuído entre os quatro estágios, sem concentração forte.")
    problema = contagem["Descobrir"] + contagem["Definir"]
    frases.append(f"No diamante do problema: {problema} de {total}. No da solução: {total - problema}.")
    return frases
