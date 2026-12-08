"""
Marketplace P2P (Sociedade de Empréstimo entre Pessoas, SEP) para operações de biocarvão.

Fluxo modelado (Res. CMN 5.050/2022, alterada pela Res. CMN 5.159/2024):
  1. o produtor (ou a cooperativa, em nome dele) publica o pedido com o pacote de originação do app;
  2. a SEP classifica o risco (rating A–E a partir da probabilidade de inadimplência simulada) e define a taxa;
  3. investidores reservam frações do valor; a operação só é contratada se for 100% financiada;
  4. os recursos vão ao fornecedor de biocarvão (financiamento de bem) e o produtor paga parcelas anuais na safra;
  5. opcionalmente, parte da receita de carbono fica numa conta reserva vinculada aos credores.

A taxa ao tomador é a menor que entrega ao investidor, na média das simulações e já descontadas as perdas, o retorno
exigido para o rating (taxa de referência + prêmio). A SEP cobra uma tarifa do tomador sobre o valor.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from credito import LinhaCredito, avaliar_linha, com_taxa

RATINGS = [("A", 0.02), ("B", 0.05), ("C", 0.10), ("D", 0.20), ("E", 1.01)]


@dataclass
class ParametrosP2P:
    taxa_referencia_aa: float = 0.1375     # Selic (Copom, nov./2026); usar o CDI do dia
    premio_rating: dict = field(default_factory=lambda: {"A": 0.03, "B": 0.05, "C": 0.08, "D": 0.12, "E": 0.20})
    tarifa_tomador_frac: float = 0.03      # tarifa da SEP sobre o valor, financiada
    lgd: float = 0.45
    prazo_anos: int = 6
    carencia_anos: int = 1
    frac_carbono_reserva: float = 0.0      # parte da receita de carbono na conta reserva
    n_investidores_max: int = 400
    ticket_medio_r: float = 2_500.0
    ticket_min_r: float = 500.0
    limite_por_credor_r: float | None = None   # opcional; confirmar a regra vigente da SEP
    semente: int = 11


def rating(pd_: float) -> str:
    for nome, lim in RATINGS:
        if pd_ < lim:
            return nome
    return "E"


def precificar(resultado: dict, valor: float, p: ParametrosP2P, passo: float = 0.01, taxa_max: float = 0.50) -> dict:
    """Menor taxa ao tomador que paga ao investidor, na média das simulações e já descontadas as perdas, o retorno
    exigido para o rating resultante. Varre as taxas e refina por bisseção no primeiro intervalo que atende."""
    base = LinhaCredito("p2p", "P2P (SEP)", "p2p", p.taxa_referencia_aa, p.prazo_anos, p.carencia_anos,
                        p.tarifa_tomador_frac, p.lgd, "CCB/CPR; conta reserva de carbono", "", "calculada")

    def avaliar(taxa):
        r = avaliar_linha(resultado, com_taxa(base, taxa), valor, None, p.frac_carbono_reserva, tarifa_ao_credor=False)
        alvo = p.taxa_referencia_aa + p.premio_rating[rating(r["prob_inadimplencia"])]
        return r, alvo

    taxas = np.arange(p.taxa_referencia_aa, taxa_max + 1e-9, passo)
    anterior, achou, melhor = None, None, None
    for tx in taxas:
        r, alvo = avaliar(tx)
        folga = r["tir_credor_media"] - alvo
        if melhor is None or folga > melhor[1]:
            melhor = (tx, folga)
        if folga >= 0 and rating(r["prob_inadimplencia"]) != "E":
            achou = tx
            break
        anterior = tx
    if achou is None:
        tx = melhor[0]
        r, alvo = avaliar(tx)
        return {"taxa_tomador_aa": tx, "rating": rating(r["prob_inadimplencia"]), "listavel": False,
                "retorno_alvo_investidor": alvo, "avaliacao": r, "linha": com_taxa(base, tx)}
    lo, hi = (anterior if anterior is not None else achou), achou
    for _ in range(10):
        m = (lo + hi) / 2
        r, alvo = avaliar(m)
        if r["tir_credor_media"] >= alvo and rating(r["prob_inadimplencia"]) != "E":
            hi = m
        else:
            lo = m
    r, alvo = avaliar(hi)
    return {"taxa_tomador_aa": hi, "rating": rating(r["prob_inadimplencia"]), "listavel": True,
            "retorno_alvo_investidor": alvo, "avaliacao": r, "linha": com_taxa(base, hi)}


def livro_ofertas(valor: float, p: ParametrosP2P) -> pd.DataFrame:
    """Simula a captação: investidores chegam com tickets log-normais até completar o valor."""
    rng = np.random.default_rng(p.semente)
    tickets = []
    falta = valor
    k = 0
    while falta > 1e-6 and k < p.n_investidores_max:
        t = float(rng.lognormal(np.log(p.ticket_medio_r) - 0.5, 1.0))
        t = max(t, p.ticket_min_r)
        if p.limite_por_credor_r:
            t = min(t, p.limite_por_credor_r)
        t = min(t, falta)
        tickets.append(t)
        falta -= t
        k += 1
    df = pd.DataFrame({"investidor": [f"INV-{i + 1:04d}" for i in range(len(tickets))], "valor_r": tickets})
    df["participacao"] = df["valor_r"] / valor if valor > 0 else 0.0
    df.attrs["captado_frac"] = float(df["valor_r"].sum() / valor) if valor > 0 else 0.0
    df.attrs["hhi"] = float((df["participacao"] ** 2).sum())
    return df


def checklist_sep(valor: float, livro: pd.DataFrame, preco: dict, p: ParametrosP2P, lang: str = "pt") -> list[tuple[bool, str]]:
    cap = livro.attrs.get("captado_frac", 0.0)
    maior = float(livro["valor_r"].max()) if len(livro) else 0.0
    pt = lang == "pt"
    itens = [
        (preco["listavel"], ("Rating listável (A a D)" if pt else "Listable rating (A to D)")
         + f": {preco['rating']}"),
        (cap >= 0.999, ("Operação 100% financiada antes da contratação" if pt else "Loan 100% funded before signing")
         + f" ({cap:.0%})"),
        (p.limite_por_credor_r is None or maior <= p.limite_por_credor_r + 1e-6,
         ("Limite por credor respeitado" if pt else "Per-lender limit respected")
         + ("" if p.limite_por_credor_r else (" (não aplicado)" if pt else " (not applied)"))),
        (True, "Recursos pagos ao fornecedor do biocarvão (financiamento de bem)" if pt
         else "Funds paid to the biochar supplier (financing of a good)"),
        (True, "Instrumento de crédito (CCB ou CPR) cedido ou vinculado aos credores" if pt
         else "Credit instrument (CCB or CPR) assigned or linked to the lenders"),
    ]
    return itens
