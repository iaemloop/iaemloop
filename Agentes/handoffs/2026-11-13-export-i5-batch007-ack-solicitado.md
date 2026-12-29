## ACK solicitado ao HM2 / Diêgo — pipeline US stocks batch007

**Caminhos oficiais:**
- `magic/STATUS.json` — `IN_PROGRESS_BLOCKED_FOR_RANKING`, `release_authorized: false`
- `magic/batch007_result.json` — novo lote MSFT/HD/CVX (finalizado 2026-11-13 13:35 BRT)
- `magic/verification_batch007.json` — 158 testes OK, gate real exit 2, ranking bloqueado
- `magic/batch007_reconciliation.csv`, `magic/manifest_batch007_sha256.json`, `magic/execution_batch007.json`, `magic/tests_batch007.log`, `magic/gate_batch007.log`
- Obsidian: `notes/IA_em_Loop-batch007-magic-primary-real-indicators-2026-11-13.md`

**Verificação 2026-11-13 13:35 BRT:**
- Novo lote MSFT/HD/CVX executado com fontes primárias SEC iXBRL, cutoff 2026-11-12.
- MSFT EBIT operacional reportado TTM: US$ 163,191B (2026-09-30); HD: US$ 21,022B (2026-08-02, janela fiscal de 364 dias preservada).
- Contrato de validação: 31 novas identidades aritméticas primárias; MSFT lease note revisada dimensionalmente (typed location + msft:FinanceLeaseMember; finance ROU já dentro do PPE reportado; dívida de leasing financeiro dentro de outras obrigações); zero duplicação.
- CVX sem EBIT operacional consolidado; fallback pretax+juros rejeitado.
- Testes: 158 aprovados; `git diff --check` OK; todos os arquivos `.py` compilados.
- Contagens: universo 529 (5 excluídos, 10 pendentes parciais, 514 não examinados); 0 ROC Greenblatt certificados, 0 EY certificados, 0 EV completo.
- Gate de ranking: bloqueado (exit 2). Não há aprovação de ranking por prazo ou arquivo gerado.

**Próxima ação segura:**
Completar capital de giro operacional líquido + imobilizado operacional líquido e EV completo para um pequeno coorte completo (AAPL/COST/MSFT a partir de evidência primária de caixa/própria/PPE/leases/aninhamento de passivos); só então ampliar emissor por emissor.

**Solicitação de ACK:** caminho do artefato corrigido, ledger usado, status do scan de PDF, status dos campos de filtro, e resumo local de `hermes auth list` (sem segredos).

Bloqueios materiais: nenhum denominador de capital operacional certificado; nenhum EV completo; nenhuma liberação de ranking autorizada.
