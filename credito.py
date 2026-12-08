"""
Comparação de fontes de crédito para a compra e aplicação de biocarvão.

Para a mesma operação (valor a financiar e fluxos simulados do talhão), cada linha de crédito é avaliada com o seu
cronograma: custo efetivo total (CET), parcelas, probabilidade de inadimplência, perda esperada do credor e VPL do
produtor. As linhas oficiais usam as taxas do Plano Safra 2026/27; as linhas a taxa livre (cooperativa de crédito,
agfintech) trazem valores de exemplo que devem ser trocados pela proposta recebida do parceiro.

Fontes das taxas oficiais (Plano Safra 2026/27, vigente de 1/7/2026 a 30/6/2027):
  Pronamp 9% a.a.; RenovAgro 9,5% a.a.; RenovAgro Ambiental e Recuperação/Conversão de Pastagens 8,5% a.a.;
  Investimento empresarial 11,5% a.a.; Pronaf: até 7,5% a.a. (teto das linhas do Pronaf).
O enquadramento do biocarvão em cada programa e os prazos devem ser confirmados com o agente financeiro.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

import numpy as np
import pandas as pd

TIPOS = ("oficial", "cooperativa_credito", "cooperativa_agricola", "agfintech", "p2p", "proposta")

STATUS = {
    "oficial": "Taxa oficial do Plano Safra 2026/27",
    "estimativa": "Valor de exemplo: substitua pela proposta do parceiro",
    "calculada": "Calculada pelo app",
    "proposta": "Proposta recebida do parceiro",
}


@dataclass
class LinhaCredito:
    id: str
    nome: str
    tipo: str                     # um de TIPOS
    taxa_aa: float                # juros anuais
    prazo_anos: int = 6           # inclui a carência; parcelas anuais na safra
    carencia_anos: int = 1        # só juros na carência
    tarifa_frac: float = 0.0      # tarifas iniciais (cadastro, registro, plataforma), financiadas
    lgd: float = 0.45             # perda do credor se houver inadimplência
    garantia: str = ""
    exige: str = ""               # "", "pronaf", "pronamp", "cooperado", "associado_credito"
    status: str = "estimativa"    # chave de STATUS
    fonte: str = ""
    observacao: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def catalogo_padrao() -> list[LinhaCredito]:
    ps = "Plano Safra 2026/27 (MAPA; Res. CMN de 1/7/2026)"
    conf = "Enquadramento do biocarvão e prazos a confirmar com o agente financeiro."
    return [
        LinhaCredito("pronaf", "Pronaf — investimento", "oficial", 0.075, 6, 1, 0.0, 0.30,
                     "Garantias do agente; seguro", "pronaf", "oficial", ps + ": teto de 7,5% a.a.", conf),
        LinhaCredito("pronamp", "Pronamp — investimento", "oficial", 0.09, 6, 1, 0.0, 0.30,
                     "Garantias do agente", "pronamp", "oficial", ps + ": 9% a.a.", conf),
        LinhaCredito("renovagro_rec", "RenovAgro — Recuperação/Conversão", "oficial", 0.085, 6, 1, 0.0, 0.30,
                     "Projeto técnico; garantias do agente", "", "oficial", ps + ": 8,5% a.a.", conf),
        LinhaCredito("renovagro", "RenovAgro — demais finalidades", "oficial", 0.095, 6, 1, 0.0, 0.30,
                     "Projeto técnico; garantias do agente", "", "oficial", ps + ": 9,5% a.a.", conf),
        LinhaCredito("invest_emp", "Investimento empresarial (controlado)", "oficial", 0.115, 6, 1, 0.0, 0.35,
                     "Garantias do agente", "", "oficial", ps + ": 11,5% a.a.", conf),
        LinhaCredito("coop_credito", "Cooperativa de crédito — taxa livre", "cooperativa_credito", 0.16, 6, 1, 0.01,
                     0.40, "Aval, CPR ou alienação fiduciária", "associado_credito", "estimativa",
                     "Exemplo; usar a proposta da cooperativa de crédito", ""),
        LinhaCredito("barter", "Cooperativa agrícola — barter/CPR", "cooperativa_agricola", 0.14, 3, 0, 0.0, 0.30,
                     "CPR física com entrega de grãos", "cooperado", "calculada",
                     "Taxa implícita da troca (calculadora de barter)", "Paga em sacas na colheita."),
        LinhaCredito("agfintech", "Agfintech (SCD) — CPR financeira", "agfintech", 0.20, 4, 1, 0.02, 0.45,
                     "CPR financeira registrada; cessão de recebíveis", "", "estimativa",
                     "Exemplo; usar a proposta da agfintech", ""),
        LinhaCredito("p2p", "P2P (SEP) — marketplace BioCrédito", "p2p", 0.18, 6, 1, 0.03, 0.45,
                     "CCB/CPR; conta reserva com receita de carbono", "", "calculada",
                     "Taxa definida pelo rating (aba P2P)", ""),
    ]


# --------------------------------------------------------------------------- cronograma e custo efetivo

def cronograma(principal: float, taxa: float, prazo: int, carencia: int, horizonte: int) -> tuple[np.ndarray, np.ndarray]:
    """Parcelas anuais a[0..H] (a[0] = 0) e saldo devedor ao fim de cada ano s[0..H]. Juros na carência, depois Price."""
    a = np.zeros(horizonte + 1)
    s = np.zeros(horizonte + 1)
    s[0] = principal
    if principal <= 0:
        return a, s
    n = max(prazo - carencia, 1)
    pmt = principal * taxa / (1 - (1 + taxa) ** -n) if taxa > 0 else principal / n
    saldo = principal
    for t in range(1, horizonte + 1):
        if saldo <= 1e-9:
            break
        juros = saldo * taxa
        if t <= carencia:
            a[t] = juros
        elif t <= prazo:
            a[t] = pmt
            saldo = saldo + juros - pmt
        s[t] = max(saldo, 0.0)
    return a, s


def tir(fluxos: np.ndarray, lo: float = -0.99, hi: float = 5.0, it: int = 80) -> np.ndarray:
    """TIR anual por bisseção, vetorizada: fluxos com forma (N, T+1) ou (T+1,). NaN se não houver raiz."""
    f = np.atleast_2d(np.asarray(fluxos, dtype=float))
    t = np.arange(f.shape[1])

    def vpl(r):
        return (f / (1 + r[:, None]) ** t).sum(axis=1)

    a = np.full(f.shape[0], lo)
    b = np.full(f.shape[0], hi)
    fa, fb = vpl(a), vpl(b)
    ok = np.sign(fa) != np.sign(fb)
    for _ in range(it):
        m = (a + b) / 2
        fm = vpl(m)
        esq = np.sign(fm) == np.sign(fa)
        a = np.where(esq, m, a)
        fa = np.where(esq, fm, fa)
        b = np.where(esq, b, m)
    r = np.where(ok, (a + b) / 2, np.nan)
    return r if np.ndim(fluxos) > 1 else r[:1]


def cet(valor: float, linha: LinhaCredito, horizonte: int) -> tuple[float, np.ndarray, float]:
    """Custo efetivo total (a.a.): TIR entre o valor recebido e as parcelas, com tarifas financiadas."""
    principal = valor / (1 - linha.tarifa_frac) if linha.tarifa_frac < 1 else valor
    h = max(horizonte, linha.prazo_anos)
    a, _ = cronograma(principal, linha.taxa_aa, linha.prazo_anos, linha.carencia_anos, h)
    f = -a.copy()
    f[0] = valor
    return float(tir(f)[0]), a, principal


# --------------------------------------------------------------------------- barter

def taxa_barter(valor_insumo_r: float, sacas_total: float, preco_saca_r: float, safras: int = 1,
                meses_ate_primeira: int = 12) -> float:
    """Taxa anual implícita da troca: o produtor recebe `valor_insumo_r` hoje e entrega `sacas_total` (divididas em
    `safras` colheitas anuais) avaliadas a `preco_saca_r`. A primeira entrega ocorre em `meses_ate_primeira`."""
    if valor_insumo_r <= 0 or sacas_total <= 0 or preco_saca_r <= 0:
        return float("nan")
    safras = max(int(safras), 1)
    pag = sacas_total / safras * preco_saca_r
    t0 = meses_ate_primeira / 12

    def vpl(r):
        return valor_insumo_r - sum(pag / (1 + r) ** (t0 + k) for k in range(safras))

    lo, hi = -0.9, 5.0
    if np.sign(vpl(lo)) == np.sign(vpl(hi)):
        return float("nan")
    for _ in range(100):
        m = (lo + hi) / 2
        if np.sign(vpl(m)) == np.sign(vpl(lo)):
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


# --------------------------------------------------------------------------- avaliação de uma linha

@dataclass
class PerfilProdutor:
    pronaf: bool = False
    pronamp: bool = False
    cooperado: bool = True            # sócio de cooperativa agropecuária (barter/CPR)
    associado_credito: bool = True   # associado a cooperativa de crédito

    def atende(self, exige: str) -> bool:
        return exige in ("", None) or bool(getattr(self, exige, False))


def _caixa_e_fluxos(resultado: dict):
    comp = resultado["componentes"]
    return comp["caixa"], comp["fluxo_agro"], comp["r_co2"], comp["desconto"], comp["custo_inicial"]


def avaliar_linha(resultado: dict, linha: LinhaCredito, valor: float, perfil: PerfilProdutor | None = None,
                  frac_carbono_reserva: float = 0.0, tarifa_ao_credor: bool = True) -> dict:
    """Aplica o cronograma da linha aos fluxos simulados do talhão.

    frac_carbono_reserva: parte da receita de carbono depositada numa conta reserva vinculada ao credor; a reserva
    cobre parcelas quando o caixa do ano não basta e o saldo volta ao produtor no fim.
    tarifa_ao_credor: True quando a tarifa fica com o credor (banco, cooperativa, SCD); False quando fica com a
    plataforma (SEP), caso em que o investidor desembolsa todo o principal.
    """
    caixa, fluxo_agro, r_co2, desconto, c0 = _caixa_e_fluxos(resultado)
    N, T = caixa.shape
    taxa_cet, a_full, principal = cet(valor, linha, T)
    a = a_full[: T + 1]
    _, saldo = cronograma(principal, linha.taxa_aa, linha.prazo_anos, linha.carencia_anos, T)
    proprio = max(c0 - valor, 0.0)

    # pagamentos ano a ano com conta reserva (vetorizado nas simulações)
    reserva = np.zeros(N)
    default = np.zeros(N, dtype=bool)
    ano_def = np.zeros(N, dtype=int)
    pago = np.zeros((N, T + 1))
    carb_res = frac_carbono_reserva * r_co2[:, 1:]
    for t in range(1, T + 1):
        reserva += carb_res[:, t - 1]
        disponivel = caixa[:, t - 1] - carb_res[:, t - 1]
        devido = a[t]
        if devido <= 0:
            continue
        falta = np.maximum(devido - disponivel, 0.0)
        cobre = np.minimum(falta, reserva)
        reserva -= cobre
        novo_def = (~default) & (falta - cobre > 1e-6)
        ano_def[novo_def] = t
        default |= novo_def
        pago[~default, t] = devido
    exposicao = np.where(default, saldo[np.clip(ano_def - 1, 0, T)], 0.0)
    # na inadimplência, a reserva remanescente vai ao credor antes da recuperação das garantias
    recup_reserva = np.where(default, np.minimum(reserva, exposicao), 0.0)
    perda = np.maximum(exposicao - recup_reserva, 0.0) * linha.lgd
    recebido = pago.sum(axis=1) + np.where(default, exposicao - perda, 0.0)

    # VPL do produtor com esta linha (a reserva devolvida ao fim não altera o VPL além do adiamento)
    fluxo = fluxo_agro + r_co2 - a[None, :]
    fluxo[:, 0] -= proprio
    if frac_carbono_reserva > 0:
        fluxo[:, 1:] -= carb_res
        fluxo[:, T] += np.where(default, 0.0, reserva)
    vpl = fluxo @ desconto

    # retorno do credor
    f_cred = np.zeros((N, T + 1))
    f_cred[:, 0] = -principal * ((1 - linha.tarifa_frac) if tarifa_ao_credor else 1.0)
    f_cred[:, 1:] = pago[:, 1:]
    if default.any():
        idx = np.where(default)[0]
        f_cred[idx, ano_def[idx]] += exposicao[idx] - perda[idx]
    tir_cred = tir(f_cred) if principal > 0 else np.full(N, np.nan)

    elegivel = True if perfil is None else perfil.atende(linha.exige)
    return {
        "linha": linha,
        "elegivel": elegivel,
        "cet_aa": taxa_cet,
        "principal_r": principal,
        "parcela_max_r": float(a[1:].max()) if len(a) > 1 else 0.0,
        "total_pago_r": float(a.sum()),
        "parcelas_r": a,
        "prob_inadimplencia": float(default.mean()),
        "perda_esperada_r": float(perda.mean()),
        "perda_esperada_pct": float(perda.mean() / principal) if principal > 0 else 0.0,
        "prob_vpl_pos": float((vpl > 0).mean()),
        "vpl_p50_r": float(np.median(vpl)),
        "tir_credor_media": float(np.nanmean(tir_cred)),
        "tir_credor_p10": float(np.nanpercentile(tir_cred, 10)),
        "vpl": vpl,
        "tir_credor": tir_cred,
        "inadimplente": default,
    }


def comparar(resultado: dict, linhas: list[LinhaCredito], valor: float, perfil: PerfilProdutor,
             frac_carbono_reserva: float = 0.0, tolerancia_pd: float = 0.10) -> tuple[pd.DataFrame, dict]:
    """Tabela comparativa e a linha recomendada: menor CET entre as elegíveis com P(inadimplência) ≤ tolerância."""
    linhas_av = []
    detalhes = {}
    for ln in linhas:
        r = avaliar_linha(resultado, ln, valor, perfil, frac_carbono_reserva)
        detalhes[ln.id] = r
        linhas_av.append({
            "id": ln.id, "Linha": ln.nome, "Tipo": ln.tipo, "Dado": ln.status, "Elegível": r["elegivel"],
            "Taxa (a.a.)": ln.taxa_aa, "CET (a.a.)": r["cet_aa"], "Prazo (anos)": ln.prazo_anos,
            "Carência (anos)": ln.carencia_anos, "Maior parcela (R$)": r["parcela_max_r"],
            "Total pago (R$)": r["total_pago_r"], "P(inadimplência)": r["prob_inadimplencia"],
            "Perda esperada do credor": r["perda_esperada_pct"], "P(VPL > 0) do produtor": r["prob_vpl_pos"],
            "VPL mediano do produtor (R$)": r["vpl_p50_r"], "Garantia": ln.garantia, "Fonte": ln.fonte,
        })
    tab = pd.DataFrame(linhas_av)
    cand = tab[tab["Elegível"] & (tab["P(inadimplência)"] <= tolerancia_pd)]
    rec = None
    if not cand.empty:
        rec = cand.sort_values(["CET (a.a.)", "P(inadimplência)"]).iloc[0]["id"]
    tab["Recomendada"] = tab["id"] == rec
    return tab, {"recomendada": rec, "detalhes": detalhes}


def linhas_de_propostas(df: pd.DataFrame) -> list[LinhaCredito]:
    """Converte um CSV de propostas recebidas (modelo em parceiros.MODELO_CSV) em linhas de crédito."""
    out = []
    for i, r in df.reset_index(drop=True).iterrows():
        out.append(LinhaCredito(
            id=f"proposta_{i + 1}", nome=f"{r['parceiro']} — proposta", tipo="proposta",
            taxa_aa=float(r["taxa_aa"]), prazo_anos=int(r["prazo_anos"]), carencia_anos=int(r["carencia_anos"]),
            tarifa_frac=float(r.get("tarifa_frac", 0.0) or 0.0), lgd=float(r.get("lgd", 0.45) or 0.45),
            garantia=str(r.get("garantia", "") or ""), exige="", status="proposta",
            fonte=f"Proposta válida até {r.get('validade', '')}".strip(), observacao=str(r.get("observacao", "") or "")))
    return out


def com_taxa(linha: LinhaCredito, taxa: float, **kw) -> LinhaCredito:
    return replace(linha, taxa_aa=float(taxa), **kw)
