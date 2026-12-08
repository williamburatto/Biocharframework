"""
Árvore de decisão para elegibilidade ao crédito de remoção de carbono por biocarvão.

Cada critério traz: etapa, camada (qualidade do material / metodologia de remoção / mercado), se é obrigatório
ou indicativo, a fonte com versão e item, e o que fazer quando reprova. Os resultados possíveis são
"ok", "falha", "falta" (dado não informado) e "na" (não se aplica à rota escolhida).

Fontes (versões consultadas em dez./2026):
  EBC 10.5  — European Biochar Certificate, Guidelines, versão 10.5E, 14 ago. 2025 (Carbon Standards Int.).
  VM0044    — Verra VM0044 Biochar Utilization in Soil and Non-Soil Applications, v1.2, 27 jun. 2025.
  IPCC 2019 — 2019 Refinement, Vol. 4, Cap. 2, Apêndice 4 (biocarvão).
  CRCF      — Reg. (UE) 2024/3012 e Reg. Delegado (UE) 2026/285 (metodologia de biocarvão, BCR); itens
              resumidos de CO2RE (2026), "Biochar Carbon Removal Standards" — conferir no Anexo do regulamento.
  Puro      — Puro.earth Biochar Methodology, Edition 2025 (CORC200+).
  SBCE      — Lei 15.042/2024 (arts. 2, 29–30, 43, 50) e Decreto 12.677/2025.
Este módulo NÃO substitui a leitura das metodologias: confira cada item na versão vigente antes de usar.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import balanco_carbono as bc

METAIS_EBC_AGRO = {"Pb": 120, "Cd": 1.5, "Cu": 100, "Ni": 50, "Hg": 1, "Zn": 400, "Cr": 90, "As": 13}  # g/t MS

ETAPAS = {
    "pt": ["1. Matéria-prima", "2. Produção", "3. Produto", "4. Permanência", "5. Uso final",
           "6. Contabilidade (ACV)", "7. Rota de crédito", "8. Verificação, registro e emissão"],
    "en": ["1. Feedstock", "2. Production", "3. Product", "4. Permanence", "5. End use",
           "6. Accounting (LCA)", "7. Crediting route", "8. Verification, registration and issuance"],
}
CAMADAS = {"pt": {"Q": "Qualidade do material", "R": "Metodologia de remoção", "M": "Mercado / regulação"},
           "en": {"Q": "Material quality", "R": "Removal methodology", "M": "Market / regulation"}}


@dataclass
class Projeto:
    """Dados do projeto (None = não informado)."""
    nome: str = "Casca de arroz — cooperativa (exemplo)"
    biogenico: bool | None = True
    residuo: bool | None = True                 # resíduo/coproduto, não cultivado para biocarvão
    lodo_esgoto: bool = False
    risco_nao_biogenico: bool = False           # p.ex. lodo com plásticos, resíduos mistos
    radiocarbono_feito: bool = False
    na_lista_positiva_ebc: bool | None = True
    temp_c: float | None = 550.0
    temperatura_monitorada: bool | None = True
    gases_queimados: bool | None = True         # alta tecnologia (VM0044: CH4 de conversão = 0)
    h_corg: float | None = 0.45
    o_corg: float | None = 0.15
    c_org: float | None = 0.49
    hap16_g_t: float | None = None              # soma dos 16 HAP (EPA), g/t MS
    metais_g_t: dict = field(default_factory=dict)   # {"Pb": 5, ...} g/t MS
    uso_solo_agricola: bool | None = True
    uso_em_ate_1_ano: bool | None = True
    dose_acumulada_t_ha: float | None = 2.0
    coordenadas_registradas: bool | None = True
    rota: str = "Puro"                          # Puro | VM0044 | CRCF | SBCE
    balanco: bc.ParametrosBalanco = field(default_factory=bc.ParametrosBalanco)


def _r(ok: bool | None) -> str:
    return "falta" if ok is None else ("ok" if ok else "falha")


def avaliar(p: Projeto, lang: str = "pt") -> dict:
    """Aplica os critérios e devolve a lista de verificações, o balanço e a conclusão."""
    en = lang == "en"
    L = (lambda a, b: b if en else a)
    rota = p.rota
    v = []

    def add(etapa, camada, crit, res, obrig, fonte, acao="", rotas=None):
        if rotas is not None and rota not in rotas:
            res = "na"
        v.append({"etapa": etapa, "camada": camada, "criterio": crit, "resultado": res, "obrigatorio": obrig,
                  "fonte": fonte, "acao": acao if res in ("falha", "falta") else ""})

    # 1. Matéria-prima
    add(0, "R", L("Biomassa biogênica, sem coprocessar material não biogênico",
                  "Biogenic biomass, no co-processing of non-biogenic material"),
        _r(p.biogenico), True, "CRCF Reg. Del. (UE) 2026/285 (BCR) — via CO2RE 2026",
        L("Separe frações fósseis (plásticos) antes da pirólise.", "Remove fossil fractions (plastics) before pyrolysis."))
    add(0, "R", L("Resíduo (não cultivado para biocarvão), com destino de base comprovado",
                  "Waste biomass (not purpose-grown), with documented baseline fate"),
        _r(p.residuo), True, "VM0044 v1.2, cond. 4 e Apêndice 2",
        L("Documente o destino atual do resíduo (decomposição ou queima sem uso energético).",
          "Document the current fate of the residue (decay or non-energy burning)."), rotas=("VM0044",))
    add(0, "Q", L("Matéria-prima na lista positiva do EBC", "Feedstock on the EBC positive list"),
        _r(p.na_lista_positiva_ebc), True, "EBC 10.5, seção 4 e lista positiva (27 jan. 2025)",
        L("Escolha matéria-prima da lista ou peça avaliação à certificadora.",
          "Choose a listed feedstock or ask the certifier for an assessment."))
    add(0, "Q", L("Lodo de esgoto: só classe EBC-Basic (sem uso no solo, salvo anexo do país)",
                  "Sewage sludge: EBC-Basic class only (no soil use unless a country annex allows)"),
        "falha" if (p.lodo_esgoto and p.uso_solo_agricola) else "ok", True, "EBC 10.5, seção 4.9",
        L("Para crédito no solo, troque ou misture a matéria-prima; o lodo pode ir para usos de material (EBC-Basic).",
          "For soil credits, change or blend the feedstock; sludge can go to material uses (EBC-Basic)."))
    if p.risco_nao_biogenico or p.lodo_esgoto:
        add(0, "R", L("Fração de carbono não biogênico medida (radiocarbono)",
                      "Non-biogenic carbon fraction measured (radiocarbon)"),
            "ok" if p.radiocarbono_feito else "falta", True, "CRCF Reg. Del. (UE) 2026/285 (BCR)",
            L("Faça o teste de 14C e desconte a fração fóssil do balanço.",
              "Run a 14C test and deduct the fossil fraction from the balance."))

    # 2. Produção
    add(1, "Q", L("Pirólise acima de 350 °C, com pouco oxigênio", "Pyrolysis above 350 °C under low oxygen"),
        "falta" if p.temp_c is None else _r(p.temp_c > 350), True, "IPCC 2019 Ap4.1; EBC 10.5, seção 2",
        L("Ajuste o reator; abaixo de 350 °C o material não é biocarvão.",
          "Adjust the reactor; below 350 °C the material is not biochar."))
    add(1, "R", L("Temperatura de produção monitorada (Tprod)", "Production temperature monitored (Tprod)"),
        _r(p.temperatura_monitorada), True, "VM0044 v1.2, seção 9.2",
        L("Instale registro contínuo de temperatura; sem ele, F_perm cai para 0,56.",
          "Install continuous temperature logging; without it, F_perm drops to 0.56."), rotas=("VM0044", "Puro", "CRCF"))
    add(1, "R", L("Gases da pirólise queimados (sem emissão de CH4)", "Pyrolysis gases combusted (no CH4 release)"),
        _r(p.gases_queimados), False, "VM0044 v1.2, seção 8.2.2 (alta tecnologia: CH4 = 0)",
        L("Sem queima dos gases, o CH4 (0,049 t/t biocarvão) é descontado.",
          "Without gas combustion, CH4 (0.049 t/t biochar) is deducted."))

    # 3. Produto
    hc_ok = None if p.h_corg is None else p.h_corg < 0.7
    add(2, "Q", L("H/Corg < 0,7 (EBC-Agro)", "H/Corg < 0.7 (EBC-Agro)"), _r(hc_ok), True,
        "EBC 10.5, Tabela 1 e seção 7.2",
        L("Aumente temperatura ou tempo de residência.", "Raise temperature or residence time."))
    add(2, "R", L("H/Corg ≤ 0,7 para uso no solo", "H/Corg ≤ 0.7 for soil use"),
        _r(None if p.h_corg is None else p.h_corg <= 0.7), True, "VM0044 v1.2, cond. 10b", rotas=("VM0044",))
    add(2, "Q", L("O/Corg < 0,4", "O/Corg < 0.4"), _r(None if p.o_corg is None else p.o_corg < 0.4), False,
        "EBC 10.5, seção 7.3 (\"deve\"; exceções após verificação)",
        L("Verifique a plausibilidade com a certificadora.", "Check plausibility with the certifier."))
    add(2, "Q", L("C orgânico declarado (o EBC não fixa mínimo)", "Organic C declared (EBC sets no minimum)"),
        _r(None if p.c_org is None else p.c_org > 0), True, "EBC 10.5, Tabela 1 e seção 7.1",
        L("Faça a análise elementar (C, H, N, O, S, cinzas).", "Run elemental analysis (C, H, N, O, S, ash)."))
    add(2, "Q", L("Soma de 16 HAP ≤ 6 g/t MS (EBC-Agro; tolerância 2,4)", "Sum of 16 PAH ≤ 6 g/t DM (EBC-Agro; tolerance 2.4)"),
        _r(None if p.hap16_g_t is None else p.hap16_g_t <= 6 + 2.4), True, "EBC 10.5, Tabela 1 e seção 7.11",
        L("Envie amostra ao laboratório; melhore a separação dos gases se reprovar.",
          "Send a sample to the lab; improve gas separation if it fails."))
    if p.metais_g_t:
        acima = [k for k, lim in METAIS_EBC_AGRO.items() if p.metais_g_t.get(k) is not None and p.metais_g_t[k] > lim]
        faltam = [k for k in METAIS_EBC_AGRO if p.metais_g_t.get(k) is None]
        res = "falha" if acima else ("falta" if faltam else "ok")
    else:
        res, acima = "falta", []
    add(2, "Q", L("Metais pesados dentro do EBC-Agro (Pb 120, Cd 1,5, Cu 100, Ni 50, Hg 1, Zn 400, Cr 90, As 13 g/t)",
                  "Heavy metals within EBC-Agro (Pb 120, Cd 1.5, Cu 100, Ni 50, Hg 1, Zn 400, Cr 90, As 13 g/t)"),
        res, True, "EBC 10.5, Tabela 2 e seção 7.5",
        L(f"Acima do limite: {', '.join(acima)}. " if acima else "", f"Above limit: {', '.join(acima)}. " if acima else "")
        + L("Analise os metais; troque ou misture a matéria-prima se reprovar.",
            "Analyse metals; change or blend the feedstock if it fails."))

    # 4. Permanência
    r_bal = bc.calcular(p.balanco)
    add(3, "R", L(f"F_perm definido ({r_bal['fperm']:.2f}; IPCC/VM0044 por temperatura)",
                  f"F_perm determined ({r_bal['fperm']:.2f}; IPCC/VM0044 by temperature)"),
        "ok" if r_bal["fperm"] > 0 else "falha", True,
        "IPCC 2019 Tab. 4Ap.2; VM0044 v1.2 Tab. 3 (8.2.2.1); Puro 2025 e CRCF usam equações próprias (200+ anos)",
        L("Informe a temperatura medida ou um laudo de persistência.", "Provide measured temperature or a persistence test."))

    # 5. Uso final
    add(4, "R", L("Aplicação em solo mineral de lavoura ou pastagem (não em áreas úmidas)",
                  "Applied to mineral cropland or grassland soil (not wetlands)"),
        _r(p.uso_solo_agricola), True, "IPCC 2019 Ap4 (validade do F_perm); VM0044 v1.2, cond. 10")
    add(4, "R", L("Biocarvão usado em até 1 ano após a produção", "Biochar used within 1 year of production"),
        _r(p.uso_em_ate_1_ano), True, "VM0044 v1.2, cond. 9", rotas=("VM0044",))
    add(4, "R", L("Dose acumulada ≤ 50 t/ha", "Cumulative dose ≤ 50 t/ha"),
        _r(None if p.dose_acumulada_t_ha is None else p.dose_acumulada_t_ha <= 50), True,
        "CRCF Reg. Del. (UE) 2026/285 (BCR) — via CO2RE 2026", rotas=("CRCF",))
    add(4, "R", L("Coordenadas de cada área de aplicação registradas (evita dupla contagem com C do solo)",
                  "Coordinates of each application site recorded (avoids double counting with soil C)"),
        _r(p.coordenadas_registradas), True, "VM0044 v1.2, seção 9.3",
        L("Registre lote, área e coordenadas no app (marco de entrega).", "Record batch, area and coordinates in the app."))

    # 6. Contabilidade
    add(5, "R", L(f"Remoção líquida positiva ({r_bal['liquida_tco2e_t_bc']:.2f} tCO2e/t biocarvão)",
                  f"Positive net removal ({r_bal['liquida_tco2e_t_bc']:.2f} tCO2e/t biochar)"),
        _r(r_bal["liquida_tco2e_t_bc"] > 0), True, "VM0044 v1.2, Eq. 15; CRCF (ACV completa, linha de base zero)")

    # 7. Rota
    situacao = {
        "Puro": ("ok", L("Puro Edition 2025 (CORC200+): aberto a projetos de qualquer país",
                         "Puro Edition 2025 (CORC200+): open to projects worldwide")),
        "VM0044": ("ok", L("Verra VM0044 v1.2: aplicável globalmente", "Verra VM0044 v1.2: applicable globally")),
        "CRCF": ("falta", L("CRCF: esquema reconhecido pela UE; confirmar elegibilidade de projetos fora da UE",
                            "CRCF: EU-recognised scheme; confirm eligibility of projects outside the EU")),
        "SBCE": ("falta", L("SBCE: CRVE depende de metodologia credenciada (Lei 15.042/2024); ainda não há",
                            "SBCE: CRVE requires an accredited methodology (Law 15,042/2024); none yet")),
    }[rota]
    add(6, "M", situacao[1], situacao[0], True,
        {"Puro": "Puro.earth (2025)", "VM0044": "Verra (2025)", "CRCF": "Reg. (UE) 2024/3012",
         "SBCE": "Lei 15.042/2024, art. 2 e Decreto 12.677/2025"}[rota],
        L("Escolha outra rota até a regra ser publicada.", "Choose another route until the rule is published."))

    # 8. Verificação, registro, emissão (procedimentos)
    for txt_pt, txt_en in (("Validação e verificação por organismo independente", "Validation and verification by an independent body"),
                           ("Registro do projeto e dos lotes no registro da metodologia", "Project and batch registration in the methodology registry"),
                           ("Emissão dos créditos após verificação", "Credit issuance after verification")):
        add(7, "M", L(txt_pt, txt_en), "pendente", True, L("Regras da rota escolhida", "Rules of the chosen route"))

    obrig_falha = [x for x in v if x["obrigatorio"] and x["resultado"] == "falha"]
    falta = [x for x in v if x["resultado"] == "falta"]
    if obrig_falha:
        concl = ("vermelho", L("Não elegível — corrija os itens reprovados", "Not eligible — fix the failed items"))
    elif falta:
        concl = ("amarelo", L("Elegível com pendências — faltam dados ou regra", "Eligible pending data or rules"))
    else:
        concl = ("verde", L("Elegível para verificação", "Eligible for verification"))
    return {"verificacoes": v, "balanco": r_bal, "conclusao": concl}
