# Odoo local — primeiro contrato de aceitação (P0)

**Estado:** fixture e probe aprovados contra Odoo 20 real em CI; cliente Flutter/Dart aprovado em CI; dispositivo Android/LAN ainda pendente. Não é uma API nova nem um backend de produção.

A referência é a revisão Flutter fixada no superproject e a [API JSON-2 de Odoo 20](https://www.odoo.com/documentation/20.0/developer/reference/external_api.html). A app já usa HTTPS, API key de utilizador, contexto de empresa e cabeçalho de base de dados opcional. Para o primeiro incremento, reutilizar modelos nativos, sem duplicar o catálogo em outro serviço.

## Fixture sintética

O repo de addons fornece o script `tests/seed_contract.py`, separado dos dados de produção e não instalado como addon. Criar uma base descartável **boteco_contract_test** Odoo 20, POS/Restaurant instalados; sem ligação a Odoo Online, pagamentos, emissão de documentos, dados pessoais ou crons de integração.

| Entidade | Requisito |
| --- | --- |
| Empresas | A e B sintéticas, IDs diferentes |
| Operador | Login `boteco.contract`, empresa atual A, apenas A em empresas permitidas; chave curta gerada na execução, permissões de leitura necessárias; nunca administrador |
| POS | Uma POS ativa de restaurante por empresa; A limita catálogo à categoria A |
| Catálogo | 2–20 variantes ativas e disponíveis na POS A, todas com categoria A e preços numéricos; incluir variante de B com empresa B e a mesma categoria para exercitar isolamento |
| Restaurant | Um piso e uma mesa ativos por POS; piso B nunca partilhado com A |
| Credencial | API key dedicada, efémera, revogada ao terminar; nenhuma password/chave no manifesto |

Não usar categorias globais como fronteira de segurança. A autorização deve ser implementada e testada no Odoo, inclusive restrições nativas `ir.access` aos pisos e mesas. Não assumir que os modelos nativos já garantem todos estes limites. Os IDs gerados pelo seed devem ser exportados num JSON local (ver [exemplo de formato](odoo-local-fixture.example.json)); IDs do exemplo não representam uma base real.

## Gate executável

A partir da raiz, depois de criar a fixture e iniciar HTTPS loopback com certificado de hostname confiável:

```sh
# Gerar a chave na fixture e inserir sem a guardar no histórico do shell.
read -rs BOTECOPRO_TEST_API_KEY; export BOTECOPRO_TEST_API_KEY
python3 scripts/odoo_local_contract.py \
  --origin https://localhost:8443 \
  --fixture .artifacts/odoo-local-fixture.json \
  --ca-file .artifacts/odoo-local-ca.pem
unset BOTECOPRO_TEST_API_KEY
```

O probe usa somente Python stdlib; a CA fornecida é usada para validação TLS/hostname, não para desativá-la. Se o certificado já for confiável pelo sistema, omitir `--ca-file`. A origem deve ser HTTPS loopback com porta explícita; o probe não aceita proxies, redirects, endereços externos, URL com credenciais ou caminhos personalizados. O cabeçalho de base de dados é fixo. A fixture deve estar realmente isolada: não encaminhar uma base de produção por túnel loopback. Nunca fornecer credenciais reais.

| Gate | Prova exigida |
| --- | --- |
| Versão | `GET /web/version` identifica Odoo 20 |
| Auth | Sem chave e chave inválida → 401/403; chave válida devolve operador A |
| Configuração | Empresa A, POS restaurante A e categoria A disponíveis |
| Catálogo | `search_count` coincide com o manifesto; páginas ordenadas, sem duplicação, campos esperados e preço válido |
| Restaurant | Piso e mesa esperados pertencem a A |
| Isolamento | Tentar ler IDs conhecidos de B (empresa, POS, produto, piso, mesa), com contexto A e B; só 401/403 ou lista vazia são aceites |

O probe nunca envia chamadas de escrita. O resultado é agregado, sem chaves nem dados de resposta. Um erro HTTP diferente de autorização não conta como isolamento bem-sucedido. Os testes unitários usam transporte simulado; não provam o comportamento do Odoo real.

## Evidência e limites

CI real: [execução inicial aprovada](https://github.com/marcelo-m7/boteco-pro/actions/runs/49118073545). A fixture criou duas empresas e a API devolveu três produtos, uma categoria, um piso e uma mesa; dez leituras negativas passaram. Testes nativos do addon validaram também rejeição de escritas sobre produtos. Não constitui auditoria de todas as permissões nem validação fiscal.

## Saída desta fase

1. Infra fornece stack descartável Odoo/PostgreSQL, versões fixadas e TLS local, sem publicar PostgreSQL ou endpoint de gestão de bases de dados.
2. Addon fornece seed determinístico e ACL/record rules testadas (incluindo negativas de escrita diretamente em Odoo tests, sem enviar escritas pelo probe).
3. Executar este gate contra Odoo real e depois o fluxo Flutter nativo com HTTPS confiável, verificando autorização, catálogo, mesas e drafts não fiscais. Não mudar o modo Odoo Online existente.
4. Adicionar CI de integração isolada e evidência sanitizada. Fiscal, pagamentos, abertura/fecho de sessões e operação offline completa são gates seguintes.

O probe e o smoke Dart passaram em servidor real descartável. O probe não certifica compliance fiscal, não prova ACL de escrita em todos os modelos e não substitui testes Flutter.

## Flutter runtime gate

The integration workflow also runs the pinned app's `test/odoo_live_smoke_test.dart` on a GitHub-hosted Linux runner. Dependencies are resolved before the ephemeral API key exists. The fixture certificate is temporarily trusted in the runner OS store and removed during cleanup. The smoke exercises the actual Dart JSON-2 transport, identity, POS, currency, pricelist if configured, sessions, payment metadata, catalog and restaurant. The service-level smoke passed in [CI 49119820416](https://github.com/marcelo-m7/boteco-pro/actions/runs/49119820416). This is a service-level test, not Android UI or offline E2E; it cannot substitute for device/LAN validation. No real Odoo Online credentials are used.
