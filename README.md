# Boteco Pro

Ecossistema de gestão de bares e restaurantes da Monynha Softwares. Este superproject coordena os componentes, contratos, decisões e versões de integração, sem duplicar o código das aplicações.

## Estado atual

| Componente | Estado |
| --- | --- |
| [Flutter](https://github.com/marcelo-m7/BotecoPro-app) — app/ | Integrado; leitura Odoo 20 e transporte de criação em CI; interface de escrita e dispositivo/LAN pendentes |
| [Website](https://github.com/marcelo-m7/BotecoPRO-website) — website/ | Integrado; documentação alinhada com Odoo 20 |
| [Addons Odoo local](https://github.com/marcelo-m7/boteco-pro-odoo) — odoo/ | Integrado; instalação e schema nativo Odoo 20.0 aprovados em CI |
| [Infraestrutura](https://github.com/marcelo-m7/boteco-pro-infra) — infra/ | Integrado; instalação e HTTPS loopback aprovados em CI |

A primeira composição preserva os gitlinks de [BotecoPRO](https://github.com/marcelo-m7/BotecoPRO), o superproject anterior. Não implica atualização das aplicações, deploy ou substituição imediata dos fluxos existentes. Git é a fonte de verdade para os commits fixados; não seguir branches flutuantes.

## Versão-alvo

Odoo Community 20.0 local e Odoo Online Enterprise SaaS 20.x para a integração fiscal. PostgreSQL 16 ou superior. A app e o website não instalam Odoo; devem respeitar o contrato JSON-2 de 20.x. Compatibilidade efetiva depende dos gates reais; nenhum ambiente fiscal é usado como fixture POS.

## Desenvolvimento

```sh
git clone --recurse-submodules https://github.com/marcelo-m7/boteco-pro.git
cd boteco-pro
make check
make doctor
make status
```

Requisitos para o workspace: Git, Make, Python 3.10+. Para desenvolver os componentes, instalar as ferramentas compatíveis com as revisões fixadas:

```sh
(cd app && flutter pub get)
(cd website && pnpm install --frozen-lockfile)
make lint
make test
make build
```

O build móvel é APK Android de debug, não distribuição de produção. Consultar a documentação e CI de cada componente para versões de Flutter/Java/Android/Node/pnpm. Os checks do superproject validam metadados e checkout, não substituem a CI nativa nem constituem testes E2E.

O MVP mantém a conexão Odoo Online existente. Não usar credenciais de produção em testes, não embutir API keys no website, não publicar dados de clientes. Stack descartável em `infra/`; nenhum deploy de produção foi realizado.

## Ambiente Odoo 20 local (teste descartável)

```sh
make local-init
make dev
make local-smoke
make down
```

A inicialização monta os addons do checkout fixado. O proxy escuta apenas em `127.0.0.1:8443`; a base e as credenciais são sintéticas. Não é um ambiente de produção. A fixture multiempresa é criada separadamente pelo workflow de integração descartável. `make down` preserva os volumes. Ver [infra/README.md](infra/README.md).

## Validação móvel e evidências

O tooling Android foi recuperado da baseline: `make tooling-test`, `make android-doctor`, `make mobile-check`, `make verify` e `make android-evidence` (somente em dispositivo/AVD isolado de teste). Consulte o [guia de tooling](scripts/README.md). O cenário sintético não contacta Odoo real. A CI do workspace executa os testes Python, mas ainda não executa o emulador.

## Primeiro gate Odoo local

O [contrato executável](contracts/odoo-local.md) verifica o perfil JSON-2 de catálogo e mesas em Odoo 20, com TLS e tentativas negativas de acesso interempresa. Os testes unitários fazem parte de `make check`; a fixture de duas empresas e o contrato HTTPS real passaram em CI, com 10 verificações negativas de leitura. A CI inclui um gate adicional para o cliente Dart real; a validação Flutter em dispositivo real e a autorização completa de operações continuam pendentes. Nenhum ambiente de produção foi alterado.

## Arquitetura e próximos passos

- [Arquitetura atual e alvo](docs/architecture.md)
- [Roadmap e critérios de aceitação](docs/roadmap.md)
- [ADR: transição edge-to-cloud](docs/adr/0002-edge-to-cloud.md)
- [Desenvolvimento](docs/development.md), [releases](docs/releases.md), [segurança](SECURITY.md)
- [Contratos](contracts/README.md)

A arquitetura alvo prevê Odoo local com addons, operação na rede do estabelecimento e sincronização contabilística/fiscal controlada com Odoo Online. Isto ainda é uma proposta, não uma funcionalidade disponível. Emissão fiscal depende de enquadramento legal e validação especializada.

## Comandas nativas — fase de validação

O teste nativo Odoo 20 comprova persistência de uma comanda de mesa em `pos.order`, repetição por UUID sem duplicação e inclusão sequencial de linhas de dois clientes, sem pagamentos/faturas. A submissão controlada, preços no servidor e concorrência HTTPS em fixture descartável passaram no PR #16. O transporte Flutter está integrado, mas não ligado à interface; reconciliação e validação em dispositivo/LAN são gates pendentes. Ver [issue #12](https://github.com/marcelo-m7/boteco-pro/issues/12) e `odoo/docs/native-drafts.md`.
