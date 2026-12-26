#!/usr/bin/env python3
"""Gate global de consistência setorial do V2.

Verifica:
- Nenhum rótulo genérico/bloqueado (Utilidades, Tecnologia, Serviços financeiros etc.)
  aparece como classificação pública final em HTML do V2.
- Cada ticker conhecido aparece com exatamente um setor canônico em todas as
  páginas/rankings gerados (classes de um mesmo emissor compartilham o setor).
- Não há setor duplicado com nomes diferentes para o mesmo emissor (ex.: PETR3/PETR4).
Falha com saída não-zero se houver inconsistência.

Uso: python3 scripts/verify_sector_taxonomy.py [--root .]
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from sector_taxonomy import SECTOR_BY_TICKER, ISSUER_FAMILIES, BLOCKED_LABELS

ROOT = Path(__file__).resolve().parents[1]

CURRENT_RANKING_FILES = (
    Path("v2/rankings/besst-buffett-b3.html"),
    Path("v2/rankings/magic-formula-b3.html"),
    Path("v2/rankings/besst-buffett-eua.html"),
    Path("v2/rankings/magic-formula-eua.html"),
)

SECTORS_BLOCKED = {
    "utilidades", "utilidade pública", "serviços públicos",
    "tecnologia", "saúde", "serviços financeiros", "materiais básicos",
    "consumo cíclico", "consumo defensivo", "industriais", "comunicação",
    "-", "", None,
}

TICKER_RE = re.compile(r"\b[A-Z]{1,6}(?:\d{1,2}|[.-][A-Z])?\b")

# Setor esperado por ticker conforme fonte canônica (scripts/sector_taxonomy.py).
EXPECTED = {
    "PETR3": "Petróleo e gás",
    "PETR4": "Petróleo e gás",
    "VALE3": "Mineração",
    "CSNA3": "Mineração/Siderurgia",
    "CMIN3": "Mineração",
    "ENGI3": "Energia elétrica",
    "ENGI11": "Energia elétrica",
    "EQTL3": "Energia elétrica",
    "TAEE11": "Transmissão de energia elétrica",
    "SBSP3": "Saneamento",
    "CSMG3": "Saneamento",
    "SAPR11": "Saneamento",
    "KLBN3": "Papel e celulose",
    "KLBN4": "Papel e celulose",
    "SUZB3": "Papel e celulose",
    "RANI3": "Papel e celulose",
    "PSSA3": "Seguros",
    "IRBR3": "Resseguros",
    "WIZC3": "Seguros e corretagem",
    "BBAS3": "Bancos",
    "BBDC3": "Bancos",
    "BBDC4": "Bancos",
    "SANB3": "Bancos",
    "SANB4": "Bancos",
    "SANB11": "Bancos",
    "SBFG3": "Bancos",
    "ITUB3": "Bancos",
    "ITUB4": "Bancos",
    "VIVT3": "Telecomunicações",
    "TIMS3": "Telecomunicações",
    "VIVA3": "Telecomunicações",
    "GOLL4": "Aviação",
    "LEVE3": "Autopeças",
    "POMO3": "Material rodoviário",
    "POMO4": "Material rodoviário",
    "MOVI3": "Locação de veículos",
    "VAMO3": "Locação de veículos e máquinas",
    "TGMA3": "Logística",
    "VIIA3": "Logística",
    "VTRU3": "Educação",
    "ANIM3": "Educação",
    "SEER3": "Educação",
    "CSED3": "Educação",
    "ASAI3": "Varejo alimentar",
    "PCAR3": "Varejo alimentar",
    "LREN3": "Varejo",
    "GMAT3": "Varejo",
    "PGMN3": "Varejo",
    "BRAV3": "Petróleo e gás",
    "RECV3": "Petróleo e gás",
    "UGPA3": "Distribuição de combustíveis",
    "CURY3": "Construção civil",
    "PLPL3": "Construção civil",
    "TEND3": "Construção civil",
    "EUCA4": "Papel e celulose",
    "MILS3": "Máquinas e equipamentos",
    "QUAL3": "Saúde",
    "ODPV3": "Saúde/Odontologia",
    "JHSF3": "Imobiliário/Shoppings",
    "AAPL": "Eletrônicos de consumo",
    "ABT": "Dispositivos médicos",
    "ADBE": "Software",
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
    "EIX": "Energia elétrica",
    "ELV": "Planos de saúde",
    "GOOG": "Plataformas digitais e publicidade",
    "GOOGL": "Plataformas digitais e publicidade",
    "HSY": "Alimentos",
    "ISRG": "Equipamentos médicos",
    "JNJ": "Farmacêutica e dispositivos médicos",
    "KLAC": "Equipamentos para semicondutores",
    "KO": "Bebidas",
    "LIN": "Gases industriais",
    "LLY": "Farmacêuticas",
    "LOW": "Varejo de materiais de construção",
    "LRCX": "Equipamentos para semicondutores",
    "MCD": "Restaurantes",
    "MDLZ": "Alimentos",
    "MDT": "Dispositivos médicos",
    "MELI": "Comércio eletrônico",
    "META": "Plataformas digitais e publicidade",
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
    "TSLA": "Automóveis",
    "TTWO": "Jogos eletrônicos",
    "TXN": "Semicondutores",
    "UNH": "Planos de saúde",
    "UNP": "Ferrovias",
    "VLID3": "Identificação digital",
    "WM": "Gestão de resíduos",
    "WMT": "Varejo alimentar",
    "ZTS": "Saúde animal",
}


def clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


KNOWN_SECTORS = {
    "bancos", "seguros", "resseguros", "seguros e corretagem",
    "petróleo e gás", "energia elétrica", "transmissão de energia elétrica",
    "saneamento", "papel e celulose", "mineração", "mineração/siderurgia",
    "eletrônicos de consumo", "plataformas digitais e publicidade",
    "semicondutores", "equipamentos para semicondutores",
    "software", "software de infraestrutura", "software industrial",
    "comércio eletrônico", "varejo alimentar", "varejo", "varejo de desconto",
    "varejo de materiais de construção", "bebidas", "alimentos",
    "alimentos e bebidas", "higiene e cuidados pessoais", "farmacêuticas",
    "farmacêutica e dispositivos médicos", "dispositivos médicos",
    "equipamentos médicos", "planos de saúde", "saúde animal", "saúde",
    "saúde/odontologia", "telecomunicações", "ferrovias",
    "logística", "locação de veículos", "locação de veículos e máquinas",
    "automóveis", "aviação", "material rodoviário", "autopeças",
    "gases industriais", "fertilizantes", "químicos especializados",
    "embalagens", "materiais de construção", "produtos e equipamentos para construção",
    "engenharia e construção", "máquinas e equipamentos",
    "imobiliário/shoppings", "imobiliário", "gestão de ativos",
    "dados financeiros e bolsas", "serviços financeiros digitais",
    "identificação digital", "residuos", "gestão de resíduos",
    "aeroespacial e defesa", "jogos eletrônicos",
    "restaurantes", "construção civil", "serviços de saúde",
    "tecnologia da saúde", "biotecnologia", "educação",
    "distribuição médica", "suprimentos médicos",
    "biotecnologia", "tecnologia da informação", "hardware de computadores",
    "equipamentos elétricos", "máquinas industriais especializadas",
    "veículos comerciais", "calçados e acessórios", "lazer",
    "mídia e entretenimento", "serviços de viagem", "resorts e cassinos",
    "insumos agrícolas", "conglomos", "conglomerados", "componentes eletrônicos",
    "reits de varejo", "reit", "repasse", "infraestrutura",
    "gás canalizado", "água e esgoto", "energia renovável",
    "geração de energia", "distribuição de energia",
    "petroquímica", "minério de ferro", "siderurgia", "siderurgica",
    "corretora", "corretagem", "administradora de cartões",
    "meios de pagamento", "banco digital", "fintech",
    "plataforma de pagamento", "processing", "adquirência",
}

def looks_like_sector(value: str) -> bool:
    v = value.strip().lower()
    return v in KNOWN_SECTORS or v in SECTORS_BLOCKED


def find_sector_cells(html_text: str) -> list[tuple[str, str]]:
    """Lê colunas por cabeçalho, inclusive tabelas com Empresa antes de Setor."""
    pairs: list[tuple[str, str]] = []
    for table in re.findall(r"<table\b[^>]*>.*?</table>", html_text, re.I | re.S):
        rows = re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.I | re.S)
        if not rows:
            continue
        headers = [clean_text(x).lower() for x in re.findall(
            r"<th\b[^>]*>(.*?)</th>", rows[0], re.I | re.S)]
        ticker_idx = next((i for i, h in enumerate(headers) if h == "ticker"), None)
        sector_idx = next((i for i, h in enumerate(headers) if h.startswith("setor")), None)
        if ticker_idx is None or sector_idx is None:
            continue
        for row in rows[1:]:
            cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)
            if len(cells) <= max(ticker_idx, sector_idx):
                continue
            ticker_text = clean_text(cells[ticker_idx])
            ticker_match = TICKER_RE.search(ticker_text)
            if ticker_match:
                pairs.append((ticker_match.group(0), clean_text(cells[sector_idx])))
    return pairs


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica consistência setorial V2")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument(
        "--scope",
        choices=("current-rankings", "v2", "all"),
        default="current-rankings",
        help="Escopo auditado; o padrão cobre somente os quatro rankings atuais.",
    )
    parser.add_argument(
        "--json-out",
        help="Grava relatório estruturado sem alterar as páginas auditadas.",
    )
    args = parser.parse_args()
    root = Path(args.root)

    errors: list[str] = []
    warnings: list[str] = []
    seen: dict[str, str] = {}
    all_tickers: set[str] = set()
    files_scanned = 0
    pairs_scanned = 0
    blocked_count = 0
    mismatch_count = 0
    file_results: list[dict] = []

    if args.scope == "current-rankings":
        paths = [root / relative for relative in CURRENT_RANKING_FILES]
    elif args.scope == "v2":
        paths = sorted((root / "v2").rglob("*.html"))
    else:
        paths = sorted(root.rglob("*.html"))

    for path in paths:
        if ".git" in path.parts or "node_modules" in path.parts:
            continue
        if not path.is_file():
            errors.append(f"Arquivo esperado ausente: {path}")
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        files_scanned += 1
        file_blocked = 0
        file_mismatches = 0
        file_pairs = 0
        for ticker, sector in find_sector_cells(text):
            pairs_scanned += 1
            file_pairs += 1
            all_tickers.add(ticker)
            sector_clean = sector.strip().lower()
            if sector_clean in SECTORS_BLOCKED or sector_clean in BLOCKED_LABELS:
                blocked_count += 1
                file_blocked += 1
                errors.append(
                    f"{path}:{ticker} → setor genérico/bloqueado '{sector}'"
                )
                continue
            expected = SECTOR_BY_TICKER.get(ticker)
            if expected is None:
                continue
            if sector_clean != expected.lower():
                mismatch_count += 1
                file_mismatches += 1
                errors.append(
                    f"{path}:{ticker} → '{sector}' (esperado '{expected}')"
                )
            seen[ticker] = sector
        file_results.append({
            "arquivo": str(path.relative_to(root)),
            "linhas_ticker_setor": file_pairs,
            "rotulos_bloqueados": file_blocked,
            "divergencias_mapa": file_mismatches,
        })

    # Consistência entre classes de mesmo emissor
    families = ISSUER_FAMILIES
    for family, members in families.items():
        sectors = {seen.get(m) for m in members if m in seen}
        sectors.discard(None)
        if len(sectors) > 1:
            errors.append(f"Família {family}: setores inconsistentes {sectors}")

    print(f"Arquivos HTML escaneados: {files_scanned}")
    print(f"Linhas ticker→setor examinadas: {pairs_scanned}; tickers distintos: {len(seen)}")
    if pairs_scanned < 20:
        errors.append(f"Cobertura insuficiente: {pairs_scanned} linhas setoriais (mínimo 20)")
    report = {
        "escopo": args.scope,
        "raiz": str(root),
        "arquivos_html": files_scanned,
        "linhas_ticker_setor": pairs_scanned,
        "tickers_distintos": len(all_tickers),
        "rotulos_bloqueados": blocked_count,
        "divergencias_mapa": mismatch_count,
        "familias_inconsistentes": sum(1 for err in errors if err.startswith("Família ")),
        "status": "reprovado" if errors else "aprovado",
        "arquivos": file_results,
        "erros": errors,
    }
    if args.json_out:
        output = Path(args.json_out)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Relatório JSON: {output}")
    if errors:
        print("\nERROS DE CONSISTÊNCIA SETORIAL:")
        for err in errors:
            print(" - " + err)
        return 1
    print("GATE SETORIAL: OK")
    if warnings:
        print("\nAVISOS:")
        for w in warnings:
            print(" - " + w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
