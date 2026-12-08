"""Identidade visual do BioCrédito Agro: cores, folha de estilo, cabeçalho ilustrado e componentes visuais.

As ilustrações são desenhos próprios em SVG (sem imagens de terceiros), para não depender de
arquivos externos nem de licenças.
"""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).with_name("assets")
LOGOS = [("logo_unisenai.png", "UniSENAI"), ("logo_udesc.png", "UDESC")]

# ----------------------------------------------------------------------------- paleta
VERDE = "#2E7D4F"
VERDE_ESCURO = "#1B4D33"
VERDE_CLARO = "#E8F2EA"
TERRA = "#8A5A35"
CARVAO = "#2B2B2B"
AMARELO = "#C98A12"
VERMELHO = "#B3261E"
FUNDO = "#FAFAF5"
CINZA = "#6B7280"

COR_SEMAFORO = {"verde": VERDE, "amarelo": AMARELO, "vermelho": VERMELHO}
FUNDO_SEMAFORO = {"verde": "#E6F2EA", "amarelo": "#FBF1DC", "vermelho": "#F8E3E1"}
ICONE_SEMAFORO = {"verde": "✔", "amarelo": "!", "vermelho": "✕"}

CSS = f"""
<style>
/* largura e respiro */
.block-container {{padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1400px;}}
/* abas em forma de pílula */
.stTabs [data-baseweb="tab-list"] {{gap: 6px; flex-wrap: wrap; border-bottom: none;}}
.stTabs [data-baseweb="tab"] {{
  background: #FFFFFF; border: 1px solid #DCE5DC; border-radius: 999px;
  padding: 6px 16px; height: auto; font-weight: 500;
}}
.stTabs [data-baseweb="tab"]:hover {{border-color: {VERDE}; color: {VERDE};}}
.stTabs [aria-selected="true"] {{background: {VERDE}; color: #FFFFFF !important; border-color: {VERDE};}}
.stTabs [aria-selected="true"] p {{color: #FFFFFF !important;}}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{display: none;}}
/* cartões de métricas */
[data-testid="stMetric"] {{
  background: #FFFFFF; border: 1px solid #E3EAE3; border-left: 5px solid {VERDE};
  border-radius: 12px; padding: 14px 16px; box-shadow: 0 1px 3px rgba(0,0,0,.05);
}}
[data-testid="stMetricLabel"] p {{color: {CINZA}; font-size: .85rem;}}
[data-testid="stMetricValue"] {{color: {VERDE_ESCURO}; font-weight: 700;}}
/* barra lateral */
[data-testid="stSidebar"] {{background: linear-gradient(180deg, {VERDE_CLARO} 0%, #F6F8F3 60%);}}
[data-testid="stSidebar"] [data-testid="stExpander"] {{
  background: #FFFFFF; border-radius: 10px; border: 1px solid #DCE5DC; margin-bottom: 8px;
}}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {{font-weight: 600; color: {VERDE_ESCURO};}}
/* botões */
.stButton button, .stDownloadButton button {{border-radius: 999px; font-weight: 600;}}
.stDownloadButton button {{background: {VERDE}; color: #FFFFFF; border: none;}}
.stDownloadButton button:hover {{background: {VERDE_ESCURO}; color: #FFFFFF;}}
/* tabelas */
[data-testid="stDataFrame"] {{border-radius: 10px; overflow: hidden; border: 1px solid #E3EAE3;}}
/* componentes próprios */
.bc-card {{background: #FFFFFF; border: 1px solid #E3EAE3; border-radius: 14px; padding: 16px 18px;
          box-shadow: 0 1px 3px rgba(0,0,0,.05); height: 100%;}}
.bc-card h4 {{margin: 6px 0 4px 0; color: {VERDE_ESCURO}; font-size: 1rem;}}
.bc-card p {{margin: 0; color: #374151; font-size: .9rem;}}
.bc-semaforo {{border-radius: 16px; padding: 18px 22px; display: flex; gap: 18px; align-items: center;
              margin: 8px 0 14px 0;}}
.bc-semaforo .bc-icone {{width: 58px; height: 58px; border-radius: 50%; color: #FFFFFF; font-size: 30px;
              font-weight: 700; display: flex; align-items: center; justify-content: center; flex: none;}}
.bc-semaforo .bc-titulo {{font-size: 1.35rem; font-weight: 700; margin: 0;}}
.bc-semaforo .bc-texto {{margin: 2px 0 8px 0; color: #374151;}}
.bc-barra {{background: rgba(0,0,0,.08); border-radius: 999px; height: 12px; position: relative; width: 100%;}}
.bc-barra > div {{height: 12px; border-radius: 999px;}}
.bc-barra .bc-marca {{position: absolute; top: -4px; width: 2px; height: 20px; background: {CARVAO};}}
.bc-legenda {{display: flex; gap: 14px; flex-wrap: wrap; font-size: .85rem; color: #374151; margin: 4px 0 10px 0;}}
.bc-legenda span::before {{content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 50%;
              margin-right: 6px; vertical-align: -1px; background: var(--cor);}}
</style>
"""

# ----------------------------------------------------------------------------- cabeçalho ilustrado
TEXTOS = {
    "pt": {"por": "Desenvolvido por", "titulo": "BioCrédito Agro",
           "sub": "Biocarvão no solo, crédito para o produtor e carbono certificado",
           "selos": ["Solo real da Embrapa", "Crédito P2P", "Mercados de carbono"]},
    "en": {"por": "Developed by", "titulo": "BioCrédito Agro",
           "sub": "Biochar in the soil, credit for farmers and certified carbon",
           "selos": ["Real Embrapa soil data", "P2P credit", "Carbon markets"]},
}

def logo_svg(tamanho: int = 46) -> str:
    """Marca do BioCrédito Agro (desenho próprio). Hexágono = cooperação; o CO2 que sai da chaminé da
    usina de pirólise é capturado, desce ao solo como biocarvão e vira o cifrão (crédito); ao lado,
    o armazém e o silo da cooperativa."""
    return f"""
<svg role="img" aria-label="BioCrédito Agro" width="{tamanho}" height="{tamanho}" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="bcHex"><path d="M32 2 L58 17 V47 L32 62 L6 47 V17 Z"/></clipPath>
    <linearGradient id="bcLogoCeu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F4FAF5"/><stop offset="1" stop-color="#D5ECDB"/></linearGradient>
  </defs>
  <g clip-path="url(#bcHex)">
    <rect width="64" height="64" fill="url(#bcLogoCeu)"/>
    <!-- cooperativa: armazém e silo -->
    <path d="M10 33 V25.5 L16 21 L22 25.5 V33 Z" fill="#1B4D33"/>
    <rect x="14.3" y="28" width="3.4" height="5" fill="#D5ECDB"/>
    <rect x="22.5" y="21" width="4.2" height="12" fill="#2E7D4F"/><path d="M22.5 21 Q24.6 17.6 26.7 21 Z" fill="#2E7D4F"/>
    <!-- usina de pirólise -->
    <rect x="39" y="23" width="14" height="10" rx="2" fill="#2B2B2B"/>
    <rect x="48.5" y="16" width="3" height="7" fill="#2B2B2B"/>
    <path d="M43.5 31.5 q-2 -2.8 0 -5.6 q2 2.8 0 5.6 Z" fill="#F08A24"/>
    <path d="M50 15.5 C 49.5 13, 45 12.6, 41 13" fill="none" stroke="#9AA5A0" stroke-width="1.4" stroke-dasharray="1.6 1.4" stroke-linecap="round"/>
    <!-- solo -->
    <rect y="33" width="64" height="11" fill="#8A5A35"/>
    <rect y="44" width="64" height="20" fill="#5E3B22"/>
    <g fill="#1E1E1E"><circle cx="13" cy="38" r="1.2"/><circle cx="51" cy="39" r="1.3"/><circle cx="14" cy="50" r="1"/><circle cx="50" cy="51" r="1.1"/><circle cx="20" cy="44" r="0.8"/><circle cx="45" cy="46" r="0.8"/></g>
    <!-- CO2 capturado -->
    <path d="M27 13 H37" stroke="#6B7280" stroke-width="1.1"/>
    <circle cx="26.3" cy="13" r="2.5" fill="#C0392B"/><circle cx="32" cy="13" r="2.9" fill="#2B2B2B"/><circle cx="37.7" cy="13" r="2.5" fill="#C0392B"/>
    <!-- carbono desce e vira cifrão no solo -->
    <path d="M32 16.4 V35" stroke="#2E7D4F" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M38 41 C 38 37, 26 37, 26 42 C 26 47, 38 46, 38 51.5 C 38 57, 26 57, 26 53"
          fill="none" stroke="#F3C969" stroke-width="3.2" stroke-linecap="round"/>
    <path d="M32 35 V59.5" stroke="#F3C969" stroke-width="2.4" stroke-linecap="round"/>
  </g>
  <path d="M32 2 L58 17 V47 L32 62 L6 47 V17 Z" fill="none" stroke="#1B4D33" stroke-width="2.6" stroke-linejoin="round"/>
</svg>
"""


_ILUSTRACAO = f"""
<svg viewBox="0 0 520 200" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="ilustração" style="width:100%;height:auto;display:block">
  <defs>
    <linearGradient id="bcCeu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#DFF0E3"/><stop offset="1" stop-color="#F7FBF5"/></linearGradient>
  </defs>
  <rect x="0" y="0" width="520" height="200" fill="url(#bcCeu)"/>
  <path d="M0 98 C 120 88, 260 92, 520 96 L520 112 L0 112 Z" fill="#B9D7A6"/>
  <rect x="0" y="110" width="520" height="34" fill="#8A5A35"/>
  <rect x="0" y="144" width="520" height="56" fill="#6E4527"/>
  <!-- cooperativa: armazém e silos -->
  <path d="M28 112 V70 L78 44 L128 70 V112 Z" fill="{VERDE_ESCURO}"/>
  <rect x="64" y="82" width="28" height="30" fill="#DFF0E3"/>
  <path d="M64 82 L92 112 M92 82 L64 112" stroke="{VERDE_ESCURO}" stroke-width="2"/>
  <text x="78" y="68" text-anchor="middle" font-family="sans-serif" font-size="12" font-weight="800" fill="#FFFFFF">COOP</text>
  <rect x="134" y="52" width="26" height="60" fill="{VERDE}"/><path d="M134 52 Q147 34 160 52 Z" fill="{VERDE}"/>
  <rect x="164" y="62" width="22" height="50" fill="{VERDE}"/><path d="M164 62 Q175 47 186 62 Z" fill="{VERDE}"/>
  <path d="M134 72 H160 M134 92 H160 M164 80 H186 M164 98 H186" stroke="#DFF0E3" stroke-width="2"/>
  <!-- usina de pirólise -->
  <rect x="330" y="58" width="84" height="54" rx="10" fill="{CARVAO}"/>
  <rect x="388" y="18" width="14" height="40" fill="{CARVAO}"/>
  <circle cx="358" cy="86" r="14" fill="#F08A24"/>
  <path d="M358 75 q8 9 0 21 q-8 -12 0 -21 Z" fill="#F3C969"/>
  <rect x="420" y="88" width="40" height="24" rx="4" fill="#4A4A4A"/>
  <path d="M414 98 H420" stroke="#4A4A4A" stroke-width="6"/>
  <text x="440" y="104" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700" fill="#FFFFFF">biochar</text>
  <!-- poluente capturado e levado ao solo -->
  <g fill="#A7B1AC"><circle cx="396" cy="12" r="10"/><circle cx="380" cy="14" r="8"/><circle cx="366" cy="18" r="6"/></g>
  <circle cx="262" cy="40" r="22" fill="#FFFFFF" stroke="{VERDE}" stroke-width="2.5"/>
  <text x="262" y="46" text-anchor="middle" font-family="sans-serif" font-size="15" font-weight="700" fill="{VERDE_ESCURO}">CO₂</text>
  <path d="M358 20 C 320 22, 300 28, 286 36" fill="none" stroke="#A7B1AC" stroke-width="3" stroke-dasharray="5 4"/>
  <path d="M262 64 V138" stroke="{VERDE}" stroke-width="4.5" stroke-linecap="round"/>
  <path d="M251 130 L262 145 L273 130" fill="none" stroke="{VERDE}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  <!-- solo, biocarvão e cifrão -->
  <g fill="#2B2B2B">
    <circle cx="40" cy="122" r="3"/><circle cx="95" cy="130" r="2.5"/><circle cx="150" cy="120" r="3.2"/><circle cx="205" cy="133" r="2.4"/>
    <circle cx="318" cy="135" r="2.6"/><circle cx="72" cy="138" r="2.2"/><circle cx="182" cy="139" r="2.6"/><circle cx="360" cy="124" r="3"/>
    <circle cx="410" cy="136" r="2.4"/><circle cx="470" cy="122" r="3"/><circle cx="125" cy="126" r="2"/><circle cx="495" cy="140" r="2.2"/>
  </g>
  <circle cx="262" cy="170" r="20" fill="#F3C969" stroke="#C98A12" stroke-width="3"/>
  <text x="262" y="180" text-anchor="middle" font-family="Arial, sans-serif" font-size="28" font-weight="800" fill="{TERRA}">$</text>
</svg>
"""


@lru_cache(maxsize=None)
def _b64(nome: str) -> str:
    """Logo em base64: procura em assets/ e na raiz do app; se não achar, usa a cópia embutida em logos_b64.py."""
    for arq in (ASSETS / nome, Path(__file__).with_name(nome)):
        if arq.exists():
            return base64.b64encode(arq.read_bytes()).decode("ascii")
    try:
        from logos_b64 import LOGOS_B64
        return LOGOS_B64.get(nome, "")
    except ImportError:
        return ""


def logos_html(altura: int = 44, lang: str = "pt", fundo: str = "#FFFFFF") -> str:
    """Faixa com os logos das instituições (UniSENAI e UDESC)."""
    imgs = "".join(f'<img src="data:image/png;base64,{_b64(n)}" alt="{alt}" title="{alt}" '
                   f'style="height:{altura}px;width:auto;border-radius:6px;display:block">'
                   for n, alt in LOGOS if _b64(n))
    if not imgs:
        return ""
    return (f'<div style="display:inline-flex;align-items:center;gap:14px;background:{fundo};border-radius:12px;'
            f'padding:6px 12px"><span style="font-size:.75rem;color:#4B5563;font-weight:600">'
            f'{TEXTOS[lang]["por"]}</span>{imgs}</div>')


def cabecalho(lang: str = "pt") -> str:
    t = TEXTOS[lang]
    selos = "".join(
        f'<span style="background:#FFFFFF;border:1px solid #CFE0D2;color:{VERDE_ESCURO};border-radius:999px;'
        f'padding:4px 12px;font-size:.82rem;font-weight:600">{s}</span>' for s in t["selos"])
    return f"""
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:18px;background:linear-gradient(120deg,{VERDE_ESCURO},{VERDE});
            border-radius:18px;padding:18px 22px;margin-bottom:14px;color:#FFFFFF">
  <div style="flex:1 1 320px;min-width:280px">
    <div style="font-size:2.0rem;font-weight:800;letter-spacing:.3px;line-height:1.1">{t['titulo']}</div>
    <div style="font-size:1.05rem;opacity:.92;margin:6px 0 12px 0">{t['sub']}</div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">{selos}</div>
    <div style="margin-top:12px">{logos_html(40, lang)}</div>
  </div>
  <div style="flex:1 1 360px;max-width:560px;border-radius:14px;overflow:hidden;border:2px solid rgba(255,255,255,.35)">
    {_ILUSTRACAO}
  </div>
</div>
"""


def marca_lateral(lang: str = "pt") -> str:
    return f"""
<div style="display:flex;align-items:center;gap:10px;margin:-6px 0 10px 0">
  {logo_svg(46)}
  <div style="font-weight:800;color:{VERDE_ESCURO};font-size:1.1rem">BioCrédito Agro</div>
</div>
"""


# ----------------------------------------------------------------------------- componentes
def cartao_semaforo(sem: str, titulo: str, texto: str, prob: float | None = None, limiar: float = 0.70,
                    rotulo_barra: str = "") -> str:
    cor, fundo, icone = COR_SEMAFORO[sem], FUNDO_SEMAFORO[sem], ICONE_SEMAFORO[sem]
    barra = ""
    if prob is not None:
        p = max(0.0, min(1.0, float(prob)))
        barra = (f'<div class="bc-barra"><div style="width:{100 * p:.0f}%;background:{cor}"></div>'
                 f'<div class="bc-marca" style="left:{100 * limiar:.0f}%"></div></div>'
                 f'<div style="font-size:.8rem;color:#4B5563;margin-top:4px">{rotulo_barra}</div>')
    return (f'<div class="bc-semaforo" style="background:{fundo};border:1px solid {cor}33">'
            f'<div class="bc-icone" style="background:{cor}">{icone}</div>'
            f'<div style="flex:1"><p class="bc-titulo" style="color:{cor}">{titulo}</p>'
            f'<p class="bc-texto">{texto}</p>{barra}</div></div>')


ICONES_PASSOS = {
    "solo": f"""<svg width="44" height="44" viewBox="0 0 44 44"><rect x="2" y="18" width="40" height="10" rx="3" fill="{TERRA}"/>
<rect x="2" y="28" width="40" height="12" rx="3" fill="#6E4527"/><circle cx="12" cy="23" r="2" fill="{CARVAO}"/>
<circle cx="26" cy="25" r="2" fill="{CARVAO}"/><path d="M22 18 V6" stroke="#3F7D3A" stroke-width="2.5"/>
<ellipse cx="17" cy="9" rx="5" ry="3" fill="#5FA34F"/><ellipse cx="27" cy="11" rx="5" ry="3" fill="#5FA34F"/></svg>""",
    "credito": f"""<svg width="44" height="44" viewBox="0 0 44 44"><rect x="4" y="10" width="36" height="24" rx="5" fill="#FFFFFF"
stroke="{VERDE}" stroke-width="2.5"/><rect x="4" y="16" width="36" height="5" fill="{VERDE}"/>
<text x="22" y="31" text-anchor="middle" font-family="sans-serif" font-size="9" font-weight="700" fill="{VERDE_ESCURO}">R$</text></svg>""",
    "carbono": f"""<svg width="44" height="44" viewBox="0 0 44 44"><circle cx="22" cy="17" r="13" fill="#FFFFFF" stroke="{VERDE}"
stroke-width="2.5"/><text x="22" y="21" text-anchor="middle" font-family="sans-serif" font-size="10" font-weight="700"
fill="{VERDE_ESCURO}">CO₂</text><path d="M22 31 V41 M17 36 L22 42 L27 36" stroke="{VERDE}" stroke-width="2.5" fill="none"
stroke-linecap="round"/></svg>""",
}


def cartoes_passos(passos: list[tuple[str, str, str]]) -> list[str]:
    """passos = [(icone, titulo, texto), ...] → lista de HTML, um por coluna."""
    return [f'<div class="bc-card">{ICONES_PASSOS[i]}<h4>{tit}</h4><p>{txt}</p></div>' for i, tit, txt in passos]


def legenda(itens: list[tuple[str, str]]) -> str:
    return '<div class="bc-legenda">' + "".join(f'<span style="--cor:{c}">{r}</span>' for c, r in itens) + "</div>"


def cor_probabilidade(p: float, limiar: float = 0.70) -> list[int]:
    """Cor RGB para mapas: vermelho → amarelo → verde, com o verde a partir do limiar."""
    if p >= limiar:
        return [46, 125, 79]
    if p >= limiar - 0.15:
        return [201, 138, 18]
    if p >= limiar - 0.30:
        return [224, 112, 60]
    return [179, 38, 30]


def segmento(st, rotulo, opcoes, format_func=lambda x: x, key=None, default=None):
    """Botões de escolha única (segmented control); cai para rádio horizontal em versões antigas."""
    default = opcoes[0] if default is None else default
    if hasattr(st, "segmented_control"):
        v = st.segmented_control(rotulo, opcoes, format_func=format_func, key=key, default=default,
                                 selection_mode="single")
        return default if v is None else v
    return st.radio(rotulo, opcoes, format_func=format_func, key=key, horizontal=True,
                    index=list(opcoes).index(default))


def rodape_lateral(lang: str = "pt") -> str:
    return f'<div style="margin-top:18px;text-align:center">{logos_html(38, lang)}</div>'


def aplicar(st, lang: str = "pt"):
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(cabecalho(lang), unsafe_allow_html=True)
