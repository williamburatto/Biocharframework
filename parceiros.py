"""
Camada de integração com parceiros financeiros (fintechs, cooperativas de crédito, cooperativas agropecuárias,
agentes do crédito rural oficial e plataformas P2P).

O app não tem contrato nem credenciais com nenhuma instituição: por isso todos os parceiros começam como
"não integrado" e a troca é feita por arquivos (pedido de cotação em JSON e propostas em CSV). Quando houver acordo,
basta informar o endereço da API e o token do parceiro: o adaptador envia o mesmo pedido por HTTP
(cliente em originacao.py) e lê a resposta no mesmo formato da planilha de propostas.
"""

from __future__ import annotations

import hashlib
import io
import json
from dataclasses import asdict, dataclass
from datetime import date

import pandas as pd

ESQUEMA_PEDIDO = "biocredito.pedido_cotacao/v1"

CANAIS = ("arquivo", "api")


@dataclass
class Parceiro:
    id: str
    nome: str
    tipo: str             # mesmo vocabulário de credito.TIPOS
    modalidades: str      # p.ex. "CPR financeira; CCB"
    canal: str = "arquivo"
    endpoint: str = ""
    status: str = "não integrado"
    exemplos: str = ""


def registro_padrao() -> list[Parceiro]:
    """Categorias de parceiros. Os nomes em `exemplos` são instituições que atuam no segmento; nenhuma está integrada."""
    return [
        Parceiro("agente_oficial", "Agente do crédito rural oficial", "oficial",
                 "Pronaf; Pronamp; RenovAgro; investimento", exemplos="bancos e cooperativas de crédito repassadores"),
        Parceiro("coop_credito", "Cooperativa de crédito", "cooperativa_credito", "CCB rural; CPR; recursos livres",
                 exemplos="Sicredi, Sicoob, Cresol"),
        Parceiro("coop_agricola", "Cooperativa agropecuária do produtor", "cooperativa_agricola",
                 "Barter; CPR física; venda a prazo safra", exemplos="a cooperativa à qual o produtor entrega a safra"),
        Parceiro("agfintech", "Agfintech (SCD)", "agfintech", "CPR financeira; antecipação de recebíveis",
                 exemplos="Agrolend, TerraMagna"),
        Parceiro("sep", "Plataforma P2P (SEP)", "p2p", "Empréstimo entre pessoas com CCB/CPR",
                 exemplos="marketplace do próprio app (simulado) ou SEP autorizada"),
    ]


def pedido_cotacao(parceiro: Parceiro, operacao: dict, risco: dict, pacote: dict | None = None) -> dict:
    """Pedido padronizado enviado a um parceiro. `operacao` e `risco` vêm da aba de crédito; `pacote`, do módulo
    de originação (já pseudonimizado e com consentimento LGPD)."""
    corpo = {
        "esquema": ESQUEMA_PEDIDO,
        "data": date.today().isoformat(),
        "parceiro": {"id": parceiro.id, "nome": parceiro.nome, "tipo": parceiro.tipo},
        "operacao": operacao,
        "risco": risco,
        "garantias_oferecidas": operacao.get("garantias", []),
        "pacote_originacao_hash": (pacote or {}).get("hash_sha256"),
        "resposta_esperada": list(MODELO_CSV.columns),
    }
    corpo["hash_pedido"] = hashlib.sha256(json.dumps(corpo, sort_keys=True, ensure_ascii=False,
                                                     default=str).encode("utf-8")).hexdigest()
    return corpo


MODELO_CSV = pd.DataFrame([
    {"parceiro": "Cooperativa de crédito X", "taxa_aa": 0.155, "prazo_anos": 6, "carencia_anos": 1,
     "tarifa_frac": 0.01, "lgd": 0.40, "garantia": "CPR + aval", "validade": "2027-01-31", "observacao": ""},
    {"parceiro": "Agfintech Y", "taxa_aa": 0.19, "prazo_anos": 4, "carencia_anos": 1,
     "tarifa_frac": 0.02, "lgd": 0.45, "garantia": "CPR financeira registrada", "validade": "2027-01-15",
     "observacao": ""},
])


def modelo_csv_bytes() -> bytes:
    buf = io.StringIO()
    MODELO_CSV.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def ler_propostas(arquivo) -> tuple[pd.DataFrame, list[str]]:
    """Lê o CSV de propostas e devolve (tabela válida, avisos)."""
    try:
        df = pd.read_csv(arquivo)
    except Exception as e:  # noqa: BLE001
        return pd.DataFrame(), [f"Arquivo ilegível: {e}"]
    obrig = ["parceiro", "taxa_aa", "prazo_anos", "carencia_anos"]
    falta = [c for c in obrig if c not in df.columns]
    if falta:
        return pd.DataFrame(), ["Colunas obrigatórias ausentes: " + ", ".join(falta)]
    avisos = []
    df = df.copy()
    for c in ("taxa_aa", "tarifa_frac", "lgd"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            if c == "taxa_aa" and (df[c] > 1).any():
                df.loc[df[c] > 1, c] = df.loc[df[c] > 1, c] / 100
                avisos.append("Taxas acima de 1 foram lidas como percentuais (ex.: 15 → 15%).")
    ok = df["taxa_aa"].between(0, 1) & (df["prazo_anos"] > 0) & (df["carencia_anos"] < df["prazo_anos"])
    if (~ok).any():
        avisos.append(f"{int((~ok).sum())} linha(s) descartada(s) por valores inválidos.")
    return df[ok].reset_index(drop=True), avisos


def enviar(parceiro: Parceiro, pedido: dict, token: str = "") -> dict:
    """Envia por API quando configurado; caso contrário devolve o pedido para download (canal arquivo)."""
    if parceiro.canal != "api" or not parceiro.endpoint:
        return {"status": "arquivo", "mensagem": "Baixe o pedido e envie ao parceiro.", "pedido": pedido}
    from originacao import ClienteAgfintech  # import tardio: evita dependência de rede no resto do app
    cli = ClienteAgfintech(base_url=parceiro.endpoint, token=token)
    try:
        return {"status": "enviado", "resposta": cli._post("/v1/cotacoes", pedido)}
    except Exception as e:  # noqa: BLE001
        return {"status": "erro", "mensagem": str(e), "pedido": pedido}
