#!/usr/bin/env python3
"""
Fonte única e canônica de classificação setorial (ticker -> setor) para o site V2 da IA em Loop.

Regra: uma empresa/emissor tem exatamente UM setor canônico, independente do ranking,
método, histórico ou página onde apareça. Classes de um mesmo emissor compartilham o
mesmo setor (ex.: PETR3/PETR4, GOOG/GOOGL, POMO3/POMO4).

Rótulos em português, específicos e não genéricos: evitar "Serviços públicos",
"Utilidades", "Tecnologia", "Saúde", "Serviços financeiros", "Materiais básicos",
"Consumo cíclico", "Consumo defensivo", "Industriais", "Comunicação" quando houver
uma atividade econômica identificável.

O mapa abaixo é a fonte de verdade. Cada entrada foi validada contra a auditoria
setorial do V2 (scratch/auditoria-setores-v2.md). Quando um ticker novo aparecer sem
mapeamento, usar `industry_to_sector()` para converter a indústria do provedor para
um rótulo PT-BR específico, e nunca publicar buckets brutos em inglês.
"""

from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]

# ----------------------------- Mapa canônico ticker -> setor -----------------------------

SECTOR_BY_TICKER: dict[str, str] = {
    # --- EUA (watchlist/rankings dólarizados) ---
    "AAPL": "Eletrônicos de consumo",
    "ABT": "Dispositivos médicos",
    "ADBE": "Software",
    "ALLE": "Soluções de acesso e segurança",
    "ALL": "Seguros",
    "AMAT": "Equipamentos para semicondutores",
    "AMZN": "Comércio eletrônico",
    "APD": "Gases industriais",
    "ASML": "Equipamentos para semicondutores",
    "AVGO": "Semicondutores",
    "BRK-B": "Seguros",
    "CB": "Seguros",
    "CF": "Fertilizantes",
    "CI": "Planos de saúde",
    "CNI": "Ferrovias",
    "COST": "Varejo alimentar",
    "CP": "Ferrovias",
    "CRM": "Software",
    "CSX": "Ferrovias",
    "DG": "Varejo de desconto",
    "DIS": "Mídia e entretenimento",
    "EIX": "Energia elétrica",
    "ELV": "Planos de saúde",
    "EXPD": "Agenciamento de cargas e logística",
    "GOOG": "Plataformas digitais e publicidade",
    "GOOGL": "Plataformas digitais e publicidade",
    "GWW": "Distribuição de suprimentos industriais",
    "HSY": "Alimentos",
    "ISRG": "Equipamentos médicos",
    "JNJ": "Farmacêutica e dispositivos médicos",
    "KLAC": "Equipamentos para semicondutores",
    "KO": "Bebidas",
    "LIN": "Gases industriais",
    "LLY": "Farmacêuticas",
    "LOW": "Varejo de materiais de construção",
    "LRCX": "Equipamentos para semicondutores",
    "LMT": "Aeroespacial e defesa",
    "MCD": "Restaurantes",
    "MDLZ": "Alimentos",
    "MDT": "Dispositivos médicos",
    "MELI": "Comércio eletrônico",
    "META": "Plataformas digitais e publicidade",
    "MKC": "Alimentos e temperos",
    "NOW": "Software",
    "NVDA": "Semicondutores",
    "ORCL": "Software de infraestrutura",
    "PEP": "Alimentos e bebidas",
    "PG": "Higiene e cuidados pessoais",
    "PGR": "Seguros",
    "PTC": "Software industrial",
    "QCOM": "Semicondutores",
    "RSG": "Gestão de resíduos",
    "SPCX": "Aeroespacial e defesa",
    "SPGI": "Dados financeiros e bolsas",
    "SYK": "Dispositivos médicos",
    "TDG": "Componentes aeroespaciais",
    "TER": "Equipamentos de teste para semicondutores",
    "TSLA": "Automóveis",
    "TTWO": "Jogos eletrônicos",
    "TXN": "Semicondutores",
    "UNH": "Planos de saúde",
    "UNP": "Ferrovias",
    "V": "Processamento de pagamentos",
    "VRT": "Infraestrutura elétrica para data centers",
    "VAMO3": "Locação de veículos e máquinas",
    "VLID3": "Identidade digital e meios de pagamento",
    "WM": "Gestão de resíduos",
    "WMT": "Varejo alimentar",
    "ZBRA": "Tecnologia de identificação e automação empresarial",
    "WIZC3": "Seguros e corretagem",
    "ZTS": "Saúde animal",
    # --- B3 (rankings reais) ---
    "ALUP11": "Energia elétrica",
    "ANIM3": "Educação superior privada",
    "ASAI3": "Atacarejo alimentar",
    "BBAS3": "Bancos",
    "BBDC3": "Bancos",
    "BBDC4": "Bancos",
    "BEEF3": "Alimentos",
    "BMGB4": "Bancos",
    "BPAC5": "Bancos",
    "BRBI11": "Bancos",
    "BRAV3": "Petróleo e gás",
    "CASH3": "Serviços financeiros digitais",
    "CEAB3": "Varejo de moda e vestuário",
    "CMIN3": "Mineração",
    "CSED3": "Educação superior privada",
    "CSNA3": "Mineração/Siderurgia",
    "CSUD3": "Serviços financeiros digitais",
    "CURY3": "Incorporação residencial",
    "ENGI3": "Energia elétrica",
    "ENGI11": "Energia elétrica",
    "EQTL3": "Energia elétrica",
    "EUCA4": "Papel e celulose",
    "GMAT3": "Varejo",
    "GOLL4": "Aviação",
    "KLBN3": "Papel e celulose",
    "KLBN4": "Papel e celulose",
    "LEVE3": "Autopeças e componentes de motores",
    "LREN3": "Varejo de moda, vestuário e calçados",
    "MILS3": "Máquinas e equipamentos",
    "MOVI3": "Locação de veículos",
    "ODPV3": "Saúde/Odontologia",
    "PETR3": "Petróleo e gás integrado",
    "PETR4": "Petróleo e gás integrado",
    "PLPL3": "Construção civil",
    "PCAR3": "Varejo alimentar",
    "PGMN3": "Varejo farmacêutico",
    "POMO3": "Fabricação de carrocerias de ônibus",
    "POMO4": "Fabricação de carrocerias de ônibus",
    "PSSA3": "Seguros",
    "QUAL3": "Saúde",
    "RANI3": "Papel e celulose",
    "RECV3": "Petróleo e gás",
    "SANB11": "Bancos",
    "SANB3": "Bancos",
    "SANB4": "Bancos",
    "SAPR11": "Saneamento",
    "SBFG3": "Bancos",
    "SEER3": "Educação superior privada",
    "SUZB3": "Papel e celulose",
    "TAEE11": "Transmissão de energia elétrica",
    "TGMA3": "Logística de veículos automotores",
    "TEND3": "Incorporação residencial",
    "UGPA3": "Distribuição de combustíveis e GLP",
    "VALE3": "Mineração de minério de ferro e metais básicos",
    "VIVA3": "Telecomunicações",
    "VIVT3": "Telecomunicações",
    "VTRU3": "Educação superior digital",
    "VIIA3": "Logística",
    "JHSF3": "Imobiliário/Shoppings",
    "TIMS3": "Telecomunicações",
    "IRBR3": "Resseguros",
    "CSMG3": "Saneamento",
    "SBSP3": "Saneamento",
}

# Conjuntos de emissor para manter consistência entre classes (não substitui o mapa acima,
# apenas reforça que classes de uma mesma empresa não podem ter setores diferentes).
ISSUER_FAMILIES: dict[str, set[str]] = {
    "PETR": {"PETR3", "PETR4"},
    "KLBN": {"KLBN3", "KLBN4"},
    "GOOG": {"GOOG", "GOOGL"},
    "POMO": {"POMO3", "POMO4"},
    "ENGI": {"ENGI3", "ENGI11"},
    "SANB": {"SANB3", "SANB4", "SANB11"},
    "BBDC": {"BBDC3", "BBDC4"},
    "ITUB": {"ITUB3", "ITUB4"},
}

# Rótulos genéricos proibidos como classificação pública final quando um específico é conhecido.
SECTORS_BLOCKED = {
    "utilidades",
    "utilidade pública",
    "serviços públicos",
    "tecnologia",
    "saúde",
    "serviços financeiros",
    "materiais básicos",
    "consumo cíclico",
    "consumo defensivo",
    "industriais",
    "comunicação",
    "basic materials",
    "financial services",
    "utilities",
    "technology",
    "healthcare",
    "communication services",
    "consumer cyclical",
    "consumer defensive",
    "industrials",
    "-",
    "",
}

# Fallback: indústria do provedor (ex.: yfinance/Fundamentus) -> rótulo PT-BR específico.
INDUSTRY_TO_SECTOR: dict[str, str] = {
    "Semiconductors": "Semicondutores",
    "Semiconductor": "Semicondutores",
    "Software - Application": "Software",
    "Software - Infrastructure": "Software de infraestrutura",
    "Software": "Software",
    "Software industrial": "Software industrial",
    "Consumer Electronics": "Eletrônicos de consumo",
    "Internet Content & Information": "Plataformas digitais e publicidade",
    "Communication Services": "Telecomunicações",
    "Telecom Services": "Telecomunicações",
    "Banks": "Bancos",
    "Bancos": "Bancos",
    "Insurance - Property & Casualty": "Seguros",
    "Insurance - Life": "Seguros",
    "Insurance - Diversified": "Seguros",
    "Insurance": "Seguros",
    "Seguros": "Seguros",
    "Planos de saúde": "Planos de saúde",
    "Healthcare Plans": "Planos de saúde",
    "Healthcare": "Saúde",
    "Medical Instruments & Supplies": "Dispositivos médicos",
    "Dispositivos médicos": "Dispositivos médicos",
    "Drug Manufacturers - General": "Farmacêuticas",
    "Drug Manufacturers - Specialty & Generic": "Farmacêuticas",
    "Farmacêuticas": "Farmacêuticas",
    "Beverages - Non-Alcoholic": "Bebidas",
    "Bebidas": "Bebidas",
    "Food & Tobacco": "Alimentos",
    "Alimentos": "Alimentos",
    "Consumer Defensive": "Consumo defensivo",  # apenas fallback, substituir se específico
    "Consumer Cyclical": "Consumo cíclico",     # apenas fallback, substituir se específico
    "Retail - Cyclical": "Varejo",
    "Varejo": "Varejo",
    "Discount Stores": "Varejo de desconto",
    "Varejo de desconto": "Varejo de desconto",
    "Grocery Stores": "Varejo alimentar",
    "Varejo alimentar": "Varejo alimentar",
    "Home Improvement Retail": "Varejo de materiais de construção",
    "Varejo de materiais de construção": "Varejo de materiais de construção",
    "Restaurants": "Restaurantes",
    "Restaurantes": "Restaurantes",
    "Utilities": "Energia elétrica",
    "Utilities - Regulated Electric": "Energia elétrica",
    "Energia elétrica": "Energia elétrica",
    "Energy": "Petróleo e gás",
    "Oil & Gas": "Petróleo e gás",
    "Petróleo e gás": "Petróleo e gás",
    "Basic Materials": "Materiais básicos",
    "Materiais básicos": "Materiais básicos",
    "Chemicals": "Gases industriais",
    "Gases industriais": "Gases industriais",
    "Fertilizers": "Fertilizantes",
    "Fertilizantes": "Fertilizantes",
    "Paper & Forest Products": "Papel e celulose",
    "Papel e celulose": "Papel e celulose",
    "Steel": "Mineração/Siderurgia",
    "Siderurgia": "Mineração/Siderurgia",
    "Mining": "Mineração",
    "Mineração": "Mineração",
    "Railroads": "Ferrovias",
    "Ferrovias": "Ferrovias",
    "Logistics": "Logística",
    "Logística": "Logística",
    "Asset Management": "Gestão de ativos",
    "Capital Markets": "Dados financeiros e bolsas",
    "Data & Exchanges": "Dados financeiros e bolsas",
    "Dados financeiros e bolsas": "Dados financeiros e bolsas",
    "Waste Management": "Gestão de resíduos",
    "Gestão de resíduos": "Gestão de resíduos",
    "Real Estate": "Imobiliário/Shoppings",
    "Imobiliário": "Imobiliário/Shoppings",
    "Education": "Educação",
    "Educação": "Educação",
    "Healthcare Equipment": "Equipamentos médicos",
    "Health Care": "Saúde",
    "Automobiles": "Automóveis",
    "Automóveis": "Automóveis",
    "Aerospace & Defense": "Aeroespacial e defesa",
    "Aeroespacial e defesa": "Aeroespacial e defesa",
    "Electric Utilities": "Energia elétrica",
    "Independent Power Producers": "Energia elétrica",
    "Gas Utilities": "Gás canalizado",
    "Water Utilities": "Saneamento",
    "Saneamento": "Saneamento",
    "Tobacco": "Bebidas",
    "Broadline Retail": "Comércio eletrônico",
    "Specialty Retail": "Varejo",
    "Apparel Retail": "Varejo de vestuário",
    "Footwear & Accessories": "Calçados e acessórios",
    "Leisure": "Lazer",
    "Hotels, Resorts & Cruise Lines": "Lazer",
    "Gaming": "Jogos eletrônicos",
    "Electronic Gaming & Multimedia": "Jogos eletrônicos",
    "Jogos eletrônicos": "Jogos eletrônicos",
    "Interactive Media & Services": "Plataformas digitais e publicidade",
    "Entertainment": "Mídia e entretenimento",
    "Media": "Mídia e entretenimento",
    "Insurance - Property & Casualty": "Seguros",
    "Property & Casualty Insurance": "Seguros",
    "Reinsurance": "Resseguros",
    "Resseguros": "Resseguros",
    "Asset Management": "Gestão de ativos",
    "Financial Data & Stock Exchanges": "Dados financeiros e bolsas",
    "Payment Processors": "Serviços financeiros digitais",
    "Software - Application": "Software",
    "Information Technology Services": "Serviços de tecnologia da informação",
    "Medical Distribution": "Distribuição médica",
    "Healthcare Services": "Serviços de saúde",
    "Building Products": "Produtos e equipamentos para construção",
    "Building Products & Equipment": "Produtos e equipamentos para construção",
    "Engineering & Construction": "Engenharia e construção",
    "Industrial Machinery": "Máquinas e equipamentos",
    "Specialty Industrial Machinery": "Máquinas industriais especializadas",
    "Electrical Components & Equipment": "Equipamentos elétricos",
    "Auto Parts": "Autopeças",
    "Autopeças": "Autopeças",
    "Trucks": "Veículos comerciais",
    "Farm & Heavy Construction Machinery": "Máquinas e equipamentos",
    "Airlines": "Aviação",
    "Aviação": "Aviação",
    "Marine Shipping": "Logística",
    "Integrated Freight & Logistics": "Logística",
    "Ground Transportation": "Logística",
    "Passenger Transportation": "Logística",
    "Hotel & Resort REITs": "Imobiliário/Shoppings",
    "REIT - Retail": "Imobiliário/Shoppings",
    "Office REITs": "Imobiliário/Shoppings",
    "Residential REITs": "Imobiliário/Shoppings",
    "Specialty REITs": "Imobiliário/Shoppings",
    "Diversified REITs": "Imobiliário/Shoppings",
    "Mortgage REITs": "Imobiliário/Shoppings",
    "Health Care REITs": "Imobiliário/Shoppings",
    "Industrial REITs": "Imobiliário/Shoppings",
    "Timber REITs": "Papel e celulose",
    "Data Center REITs": "Imobiliário/Shoppings",
    "Infrastructure REITs": "Imobiliário/Shoppings",
    "Communications Equipment": "Equipamentos de telecomunicações",
    "Consumer Discretionary Distribution": "Varejo",
    "Consumer Staples Distribution": "Varejo alimentar",
    "Personal Care Products": "Higiene e cuidados pessoais",
    "Household Products": "Higiene e cuidados pessoais",
    "Cosmetics": "Higiene e cuidados pessoais",
    "Distributors": "Distribuição",
    "Drug Distribution": "Distribuição médica",
    "Drug Manufacturers": "Farmacêuticas",
    "Health Care Providers & Services": "Serviços de saúde",
    "Health Care Technology": "Tecnologia da saúde",
    "Life Sciences Tools & Services": "Equipamentos médicos",
    "Pharmaceuticals": "Farmacêuticas",
    "Biotechnology": "Biotecnologia",
    "Health Care Facilities": "Serviços de saúde",
    "Managed Health Care": "Planos de saúde",
    "Health Care Supplies": "Suprimentos médicos",
    "Specialty Chemicals": "Químicos especializados",
    "Commodity Chemicals": "Químicos",
    "Industrial Gases": "Gases industriais",
    "Construction Materials": "Materiais de construção",
    "Containers & Packaging": "Embalagens",
    "Metal & Glass Containers": "Embalagens",
    "Paper Packaging": "Embalagens de papel",
    "Forest Products": "Papel e celulose",
    "Specialized REITs": "Imobiliário/Shoppings",
    "Hotel & Resort REITs": "Imobiliário/Shoppings",
    "Self Storage REITs": "Imobiliário/Shoppings",
    "Timber REITs": "Papel e celulose",
    "Data Center REITs": "Imobiliário/Shoppings",
    "Infrastructure REITs": "Imobiliário/Shoppings",
    "Communications Equipment": "Equipamentos de telecomunicações",
    "Wireless Telecommunication Services": "Telecomunicações",
    "Diversified Telecommunication Services": "Telecomunicações",
    "Telecom Services": "Telecomunicações",
    "Integrated Telecommunication Services": "Telecomunicações",
    "Broadcasting": "Mídia e entretenimento",
    "Movies & Entertainment": "Mídia e entretenimento",
    "Interactive Home Entertainment": "Jogos eletrônicos",
    "Internet & Direct Marketing Retail": "Comércio eletrônico",
    "Catalog Retail": "Varejo",
    "Department Stores": "Varejo",
    "General Merchandise Stores": "Varejo",
    "Discount Stores": "Varejo de desconto",
    "Food Retail": "Varejo alimentar",
    "Consumer Staples": "Consumo defensivo",
    "Consumer Discretionary": "Consumo cíclico",
    "Industrials": "Industriais",
    "Materials": "Materiais básicos",
    "Energy": "Petróleo e gás",
    "Utilities": "Energia elétrica",
    "Communication Services": "Telecomunicações",
    "Consumer Defensive": "Consumo defensivo",
    "Consumer Cyclical": "Consumo cíclico",
    "Financial Services": "Serviços financeiros",
    "Real Estate": "Imobiliário/Shoppings",
}

# Rótulos genéricos conhecidos (em inglês ou português) que NÃO devem aparecer publicados
# sem classificação mais específica.
BLOCKED_LABELS = {
    "utilities", "serviços públicos", "utilidade pública", "utilidades",
    "technology", "tecnologia", "industrials", "industriais",
    "financial services", "serviços financeiros", "healthcare", "saúde",
    "communication services", "comunicação", "basic materials", "materiais básicos",
    "consumer cyclical", "consumo cíclico", "consumer defensive", "consumo defensivo",
    "consumer discretionary", "consumo discricionário", "materiales básicos",
    "services", "serviços", "nao classificado", "não classificado",
    "sem classificação", "outros", "other", "-", "",
}


def normalize_ticker(ticker: str) -> str:
    t = str(ticker or "").strip().upper()
    # Normaliza sufixo .SA se vier
    if t.endswith(".SA"):
        t = t[:-3]
    return t


def sector_for_ticker(ticker: str, *, industry: Optional[str] = None,
                      raw_sector: Optional[str] = None) -> Optional[str]:
    """
    Retorna o setor canônico para um ticker.

    Ordem de resolução:
      1. Mapa canônico ticker -> setor (fonte de verdade).
      2. Indústria conhecida via INDUSTRY_TO_SECTOR (fallback específico, não bucket bruto).
      3. Nenhum setor (None) - não inventar.
    """
    t = normalize_ticker(ticker)
    if not t:
        return None
    if t in SECTOR_BY_TICKER:
        return SECTOR_BY_TICKER[t]
    if industry:
        canon = INDUSTRY_TO_SECTOR.get(industry.strip())
        if canon and canon.lower() not in SECTORS_BLOCKED:
            return canon
    if raw_sector:
        canon = INDUSTRY_TO_SECTOR.get(raw_sector.strip())
        if canon and canon.lower() not in SECTORS_BLOCKED:
            return canon
    return None


def ticker_family(ticker: str) -> str:
    """Agrupa classes de um mesmo emissor: PETR3/PETR4 -> PETR."""
    t = normalize_ticker(ticker)
    match = re.match(r"([A-Z]+)", t)
    return match.group(1) if match else t


def issuer_key(ticker: str, company: Optional[str] = None) -> str:
    """Identidade de emissor sem mesclar fundamentos de papéis diferentes."""
    t = normalize_ticker(ticker)
    if t in {"GOOG", "GOOGL"}:
        return "US:ALPHABET"
    if re.fullmatch(r"[A-Z]{4,6}\d{1,2}", t):
        match = re.match(r"[A-Z]+", t)
        return "BR:" + (match.group(0) if match else t)
    if company:
        name = str(company).lower().strip()
        for token in (" class a", " class b", " class c", " incorporated", " inc.",
                      " inc", " corporation", " corp.", " corp", " company", " co.",
                      " plc", " ltd.", " ltd", " sa", " sa.", " s.a."):
            name = name.replace(token, "")
        name = re.sub(r"\s+", " ", name).strip(" ,.-")
        if name:
            return "US:" + name
    return "T:" + t


def canonicalize_rows(rows, ticker_key: str = "ticker",
                      industry_key: Optional[str] = "industria",
                      sector_key: str = "setor") -> list[dict]:
    """Retorna cópia das linhas com a coluna setor resolvida pelo mapa canônico."""
    out = []
    for row in rows:
        new_row = dict(row)
        ticker = new_row.get(ticker_key, "")
        sector = sector_for_ticker(
            ticker,
            industry=new_row.get(industry_key) if industry_key else None,
            raw_sector=new_row.get("sector") or new_row.get(setor_key),
        )
        new_row[sector_key] = sector if sector is not None else (
            new_row.get(sector_key) or "-")
        out.append(new_row)
    return out


def load_map_from_csv(path: Path) -> dict[str, str]:
    """Carrega um mapa ticker->setor de CSV (colunas: ticker,setor)."""
    result: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            t = normalize_ticker(row.get("ticker", ""))
            s = (row.get("setor") or "").strip()
            if t and s:
                result[t] = s
    return result


def export_map_to_json(path: Path) -> None:
    """Exporta o mapa canônico para JSON (uma linha por entrada, ordenado)."""
    data = {t: SECTOR_BY_TICKER[t] for t in sorted(SECTOR_BY_TICKER)}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def blocked_label(label: Optional[str]) -> bool:
    if not label:
        return True
    return label.strip().lower() in BLOCKED_LABELS or label.strip() in SECTORS_BLOCKED
