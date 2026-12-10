"""Base de solos de regiões agrícolas de outros países (SoilGrids 2.0) e triagem de aptidão ao biocarvão.

Como a base é feita
- Para cada país há uma lista de regiões agrícolas, identificadas por uma cidade de referência
  (coordenadas aproximadas do centro urbano).
- Em volta de cada cidade, `gerar()` lê os mapas agregados de 5 km do SoilGrids 2.0 (Poggio et al., 2021,
  CC BY 4.0) numa janela de 7 × 7 pixels (cerca de 35 × 35 km).
- Cada pixel vira um "perfil estimado" no esquema `paises.ESQUEMA_SOLO`: pH em água, argila e carbono
  orgânico na camada 0–20 cm.
- A V% é estimada pelo pH com a relação calibrada nos perfis medidos do BDsolos (Brasil). Fora do Brasil
  ela é uma aproximação.
- Pixels sem dado (áreas urbanas, água) ficam de fora.

O resultado é salvo em `solos_mundo.csv`, porque os mapas (cerca de 70 MB) não vão para o repositório.

Limitações (mostradas no app)
- São estimativas de mapa, sem calibração local, e a janela inclui áreas não agrícolas.
- Para uso comercial num país, substitua por perfis medidos: WoSIS/ISRIC, LUCAS (UE), NCSS/SSURGO (EUA)
  ou a rede nacional. O script do Earth Engine aceita qualquer país e uma máscara de lavoura.

Triagem de resposta em produtividade (`classe_resposta`)
- A meta-análise de Jeffery et al. (2017, Environ. Res. Lett. 12:053001) encontrou um ganho médio de
  cerca de 25% nos trópicos e nenhum ganho médio em clima temperado.
- O ganho se concentra em solos ácidos e de baixa fertilidade (efeito corretivo).
- A regra simples deste módulo usa a latitude como zona climática e o pH do pixel. É uma triagem para
  priorizar regiões, não uma previsão.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ARQUIVO = Path(__file__).with_name("solos_mundo.csv")

# país: (nome pt, nome en, [(região, cidade de referência, lat, lon)])
REGIOES = {
    "AR": ("Argentina", "Argentina", [
        ("Buenos Aires", "Pergamino", -33.89, -60.57), ("Córdoba", "Marcos Juárez", -32.70, -62.10),
        ("Santa Fe", "Rafaela", -31.25, -61.49), ("Córdoba", "Río Cuarto", -33.13, -64.35),
        ("Corrientes", "Mercedes", -29.18, -58.08), ("Chaco", "Charata", -27.22, -61.19)]),
    "PY": ("Paraguai", "Paraguay", [
        ("Itapúa", "Hohenau", -27.08, -55.65), ("Alto Paraná", "Santa Rita", -25.79, -55.09),
        ("Canindeyú", "Katueté", -24.25, -54.75), ("San Pedro", "San Pedro", -24.10, -56.95),
        ("Caaguazú", "Caaguazú", -25.45, -56.02)]),
    "UY": ("Uruguai", "Uruguay", [
        ("Río Negro", "Young", -32.70, -57.63), ("Soriano", "Mercedes", -33.25, -58.03),
        ("Treinta y Tres", "Treinta y Tres", -33.23, -54.38), ("Paysandú", "Paysandú", -32.32, -58.08),
        ("Tacuarembó", "Tacuarembó", -31.71, -55.98)]),
    "BO": ("Bolívia", "Bolivia", [
        ("Santa Cruz", "Montero", -17.34, -63.25), ("Santa Cruz", "San Julián", -16.91, -62.62),
        ("Santa Cruz", "Cuatro Cañadas", -17.42, -62.15)]),
    "CO": ("Colômbia", "Colombia", [
        ("Meta", "Puerto López", 4.08, -72.96), ("Meta", "Puerto Gaitán", 4.31, -72.08),
        ("Meta", "Villavicencio", 4.14, -73.63), ("Tolima", "Espinal", 4.15, -74.88),
        ("Córdoba", "Montería", 8.75, -75.88), ("Valle del Cauca", "Palmira", 3.54, -76.30)]),
    "PE": ("Peru", "Peru", [
        ("San Martín", "Tarapoto", -6.49, -76.36), ("Piura", "Piura", -5.19, -80.63),
        ("Lambayeque", "Chiclayo", -6.77, -79.84), ("Ucayali", "Pucallpa", -8.38, -74.55)]),
    "MX": ("México", "Mexico", [
        ("Sinaloa", "Culiacán", 24.80, -107.39), ("Jalisco", "Ameca", 20.55, -104.05),
        ("Chiapas", "Villaflores", 16.23, -93.27), ("Veracruz", "Córdoba", 18.88, -96.93),
        ("Tamaulipas", "Río Bravo", 25.99, -98.09), ("Campeche", "Hopelchén", 19.75, -89.85)]),
    "US": ("Estados Unidos", "United States", [
        ("Iowa", "Ames", 42.03, -93.62), ("Illinois", "Champaign", 40.12, -88.24),
        ("Nebraska", "Grand Island", 40.92, -98.34), ("Arkansas", "Stuttgart", 34.50, -91.55),
        ("California", "Colusa", 39.21, -122.01), ("Georgia", "Tifton", 31.45, -83.51),
        ("Kansas", "Salina", 38.84, -97.61)]),
    "IN": ("Índia", "India", [
        ("Punjab", "Moga", 30.82, 75.17), ("Haryana", "Karnal", 29.69, 76.99),
        ("Uttar Pradesh", "Meerut", 28.98, 77.71), ("West Bengal", "Bardhaman", 23.23, 87.86),
        ("Andhra Pradesh", "Eluru", 16.71, 81.10), ("Maharashtra", "Akola", 20.70, 77.00),
        ("Karnataka", "Mandya", 12.52, 76.90), ("Odisha", "Cuttack", 20.46, 85.88),
        ("Madhya Pradesh", "Vidisha", 23.52, 77.81)]),
    "ID": ("Indonésia", "Indonesia", [
        ("Lampung", "Metro", -5.11, 105.31), ("Jawa Barat", "Karawang", -6.30, 107.30),
        ("Jawa Timur", "Ngawi", -7.40, 111.45), ("Sumatera Selatan", "Kayu Agung", -3.40, 104.83),
        ("Riau", "Pekanbaru", 0.50, 101.45), ("Sulawesi Selatan", "Sidenreng Rappang", -3.95, 119.85),
        ("Kalimantan Tengah", "Sampit", -2.53, 112.95)]),
    "VN": ("Vietnã", "Vietnam", [
        ("Cần Thơ", "Cần Thơ", 10.03, 105.78), ("An Giang", "Long Xuyên", 10.38, 105.42),
        ("Đồng Tháp", "Cao Lãnh", 10.46, 105.63), ("Thái Bình", "Thái Bình", 20.45, 106.34),
        ("Đắk Lắk", "Buôn Ma Thuột", 12.67, 108.04), ("Nghệ An", "Vinh", 18.68, 105.68)]),
    "TH": ("Tailândia", "Thailand", [
        ("Suphan Buri", "Suphan Buri", 14.47, 100.12), ("Khon Kaen", "Khon Kaen", 16.44, 102.83),
        ("Nakhon Ratchasima", "Nakhon Ratchasima", 14.97, 102.10),
        ("Ubon Ratchathani", "Ubon Ratchathani", 15.24, 104.85), ("Chiang Rai", "Chiang Rai", 19.91, 99.83)]),
    "PH": ("Filipinas", "Philippines", [
        ("Nueva Ecija", "Cabanatuan", 15.49, 120.97), ("Isabela", "Ilagan", 17.15, 121.89),
        ("Iloilo", "Iloilo", 10.72, 122.56), ("Bukidnon", "Malaybalay", 8.15, 125.13),
        ("Camarines Sur", "Naga", 13.62, 123.19)]),
    "KE": ("Quênia", "Kenya", [
        ("Nakuru", "Nakuru", -0.30, 36.07), ("Uasin Gishu", "Eldoret", 0.52, 35.27),
        ("Trans Nzoia", "Kitale", 1.02, 35.00), ("Kakamega", "Kakamega", 0.28, 34.75),
        ("Meru", "Meru", 0.05, 37.65), ("Embu", "Embu", -0.53, 37.45)]),
    "GH": ("Gana", "Ghana", [
        ("Ashanti", "Ejura", 7.38, -1.36), ("Northern", "Tamale", 9.40, -0.84),
        ("Bono East", "Techiman", 7.59, -1.94), ("Volta", "Ho", 6.60, 0.47), ("Upper West", "Wa", 10.06, -2.50)]),
    "NG": ("Nigéria", "Nigeria", [
        ("Kaduna", "Zaria", 11.07, 7.70), ("Kano", "Kano", 12.00, 8.52), ("Benue", "Makurdi", 7.73, 8.54),
        ("Niger", "Bida", 9.08, 6.01), ("Oyo", "Ogbomosho", 8.13, 4.24), ("Kebbi", "Argungu", 12.74, 4.53)]),
    "FR": ("França", "France", [
        ("Centre-Val de Loire", "Chartres", 48.45, 1.49), ("Grand Est", "Châlons-en-Champagne", 48.96, 4.36),
        ("Nouvelle-Aquitaine", "Agen", 44.20, 0.62), ("Hauts-de-France", "Amiens", 49.89, 2.30)]),
    "DE": ("Alemanha", "Germany", [
        ("Sachsen-Anhalt", "Magdeburg", 52.10, 11.40), ("Niedersachsen", "Hildesheim", 52.15, 9.95),
        ("Bayern", "Straubing", 48.88, 12.57), ("Mecklenburg-Vorpommern", "Güstrow", 53.79, 12.17)]),
    "ES": ("Espanha", "Spain", [
        ("Castilla y León", "Valladolid", 41.65, -4.72), ("Andalucía", "Córdoba", 37.88, -4.78),
        ("Aragón", "Huesca", 42.14, -0.41), ("Extremadura", "Badajoz", 38.88, -6.97)]),
    "IT": ("Itália", "Italy", [
        ("Piemonte", "Vercelli", 45.32, 8.42), ("Lombardia", "Cremona", 45.13, 10.02),
        ("Emilia-Romagna", "Ferrara", 44.84, 11.62), ("Puglia", "Foggia", 41.46, 15.55)]),
}

TROPICO = 23.44
SUBTROPICO = 35.0


def zona_climatica(lat: float) -> str:
    a = abs(lat)
    return "tropical" if a < TROPICO else ("subtropical" if a < SUBTROPICO else "temperado")


def classe_resposta(zona: str, ph: float) -> str:
    """Triagem: 'alta', 'media' ou 'baixa' chance de ganho de produtividade (ver docstring do módulo)."""
    if zona == "temperado" or ph >= 6.5:
        return "baixa"
    return "alta" if ph < 5.5 else "media"


def gerar(janela: int = 3) -> pd.DataFrame:
    """Lê os mapas do SoilGrids (pasta dados_soilgrids) e monta a base. Uso offline: `python solos_mundo.py`."""
    import soilgrids
    from paises import v_pct_de_ph
    linhas = []
    for cod, (_, _, regs) in REGIOES.items():
        for regiao, cidade, lat, lon in regs:
            v = {var: soilgrids.valor_0_20(var, [lat], [lon], janela)[0] for var in ("phh2o", "clay", "soc")}
            n = len(v["phh2o"])
            lado = 2 * janela + 1
            for k in range(n):
                ph, arg, c = float(v["phh2o"][k]), float(v["clay"][k]), float(v["soc"][k])
                if not (np.isfinite(ph) and np.isfinite(arg) and np.isfinite(c)):
                    continue
                dl, dc = divmod(k, lado)
                linhas.append({
                    "id_perfil": f"SG-{cod}-{cidade}-{k:02d}".replace(" ", "_"), "pais": cod, "regiao": regiao,
                    "municipio": cidade, "lat": round(lat + (dl - janela) * 0.045, 4),
                    "lon": round(lon + (dc - janela) * 0.045 / max(np.cos(np.radians(lat)), 0.2), 4),
                    "ph": round(ph, 2), "v_pct": round(float(np.clip(v_pct_de_ph(ph), 5, 95)), 1),
                    "argila_pct": round(arg, 1), "c_org_gkg": round(c, 1),
                    "fonte": "SoilGrids 2.0, 5 km (estimado)",
                })
    return pd.DataFrame(linhas)


def carregar() -> pd.DataFrame:
    if not ARQUIVO.exists():
        return pd.DataFrame()
    df = pd.read_csv(ARQUIVO)
    df["zona"] = df["lat"].map(zona_climatica)
    df["classe_resposta"] = [classe_resposta(z, p) for z, p in zip(df["zona"], df["ph"])]
    return df


def nome_pais(cod: str, lang: str = "pt") -> str:
    r = REGIOES.get(cod)
    return cod if r is None else (r[0] if lang == "pt" else r[1])


def resumo_regioes(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["pais", "regiao", "municipio"], sort=False)
    out = g.agg(lat=("lat", "mean"), lon=("lon", "mean"), n_perfis=("id_perfil", "size"),
                ph_mediano=("ph", "median"), argila_pct=("argila_pct", "median"),
                c_org_gkg=("c_org_gkg", "median"),
                frac_acido=("ph", lambda s: float((s < 5.5).mean())),
                frac_alta=("classe_resposta", lambda s: float((s == "alta").mean())),
                frac_media=("classe_resposta", lambda s: float((s == "media").mean())),
                zona=("zona", "first")).reset_index()
    out["prioridade"] = out["frac_alta"] + 0.5 * out["frac_media"]
    return out


def resumo_paises(df: pd.DataFrame) -> pd.DataFrame:
    r = resumo_regioes(df)
    g = df.groupby("pais", sort=False)
    out = g.agg(n_regioes=("municipio", "nunique"), n_perfis=("id_perfil", "size"),
                ph_mediano=("ph", "median"), c_org_gkg=("c_org_gkg", "median"),
                frac_acido=("ph", lambda s: float((s < 5.5).mean())),
                frac_alta=("classe_resposta", lambda s: float((s == "alta").mean())),
                frac_media=("classe_resposta", lambda s: float((s == "media").mean()))).reset_index()
    out["prioridade"] = out["frac_alta"] + 0.5 * out["frac_media"]
    out["zonas"] = out["pais"].map(lambda c: ", ".join(sorted(r.loc[r["pais"] == c, "zona"].unique())))
    return out.sort_values("prioridade", ascending=False).reset_index(drop=True)


def perfis_pais(df: pd.DataFrame, cod: str, regioes: list[str] | None = None) -> pd.DataFrame:
    """Perfis no esquema paises.ESQUEMA_SOLO, prontos para a simulação."""
    q = df[df["pais"] == cod]
    if regioes:
        q = q[q["municipio"].isin(regioes)]
    return q[["id_perfil", "pais", "regiao", "municipio", "lat", "lon", "ph", "v_pct", "argila_pct",
              "c_org_gkg", "fonte"]].reset_index(drop=True)


def clima_predominante(df: pd.DataFrame) -> str:
    """'tropical' se a maioria dos perfis está em zona tropical ou subtropical; senão 'temperado'."""
    return "temperado" if (df["lat"].map(zona_climatica) == "temperado").mean() > 0.5 else "tropical"


if __name__ == "__main__":
    base = gerar()
    base.to_csv(ARQUIVO, index=False)
    print(f"{len(base)} perfis estimados em {base['pais'].nunique()} países -> {ARQUIVO.name}")
