# Frontend: Portfólio e sessão por inatividade

## Escopo local

- Base: `origin/main` em `9c4873bc172bc46dbdc2cd793f466016b88aa19c`.
- Política: 10 minutos sem atividade, coerente entre clientes legado/V2 e navegação pública.
- Rótulos visíveis: Portfólio; caminhos, IDs, slugs de carteiras e sandbox preservados.
- Entrada e páginas protegidas mostram estado neutro de validação antes de exibir login. Esse estado de apresentação não concede autorização.
- `getUser`, aprovação atual e leituras privadas sob RLS continuam obrigatórios. Respostas atrasadas após expiração/logout não podem reaprovar a sessão ou repovoar o iframe.
- Sem migração, escrita no Supabase, adição ou alteração de dados de custódia, push ou publicação.

## Regressões

```sh
node scripts/test_session_continuity.cjs
python3 -m unittest discover -s tests -p 'test_private_custody_v2.py'
python3 tests/test_auth_navigation.py
```

O último comando requer Playwright e Chrome. No macOS em que o Node empacotado pelo Playwright não carrega, use:

```sh
PLAYWRIGHT_NODEJS_PATH="$(command -v node)" python3 tests/test_auth_navigation.py
```

A validação local usou ambiente isolado em
`/Users/diegoteixeira/.hermes/cache/scratch/iaemloop-frontend-qa-venv`.
`CHROME_BIN` permite selecionar o executável do Chrome; o padrão é o Chrome instalado em `/Applications`.

Resultados executados:

- `SESSION_CONTINUITY_OK`: defaults de 10 minutos, timer antigo relê atividade de outra aba, saída persiste atividade, expiração não ressuscita e logout compartilhado limpa estado.
- 10 testes de navegador passaram; percorrem 13 shells privados, entrada autenticada sem formulário intermediário, anonimato, revogação, erro de validação, expiração durante aprovação, recuperação inválida e logout real entre duas abas. Auth é uma fixture sintética e tráfego externo é bloqueado.
- 3 testes de shell/custódia V2 passaram.
- Contratos de 155 HTML modificados comparados com a base: URLs, IDs, slugs, destinos dos formulários e sandbox preservados, desconsiderando somente versões de cache.

## Gates executados

```sh
python3 v2/tools/build.py
python3 scripts/verify_no_private_custody_public.py
python3 scripts/verify_phase1_multiuser_security.py
python3 scripts/verify_phase1_frontend_security.py
python3 v2/tools/verify_routes.py
python3 v2/tools/verify_public_privacy.py
python3 v2/tools/verify_ranking_alignment.py
node --check js/iaemloop-auth.js
node --check js/v2/auth.js
node --check js/v2/shell.js
python3 -m py_compile v2/tools/build.py tests/test_auth_navigation.py
git diff --check
```

Todos passaram. O build regenerou 135 páginas V2 e preservou 111 posts; os diffs editoriais gerados são de branding/versão de assets, sem reescrita do conteúdo analítico.

## Limites

Testes com fixtures não comprovam login real, isolamento remoto atual ou renderização de custódia real. Não houve alteração nem verificação autenticada em produção. A expiração no frontend não é revogação administrativa de tokens no servidor; autorização/RLS continua responsabilidade do backend existente. A mudança precisa ser integrada e publicada separadamente sob autorização.
