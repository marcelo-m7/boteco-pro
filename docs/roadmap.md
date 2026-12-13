# Roadmap do ecossistema

| Prioridade | Entrega | Critério de aceitação |
| --- | --- | --- |
| P0 | Fundação do superproject | Gitlinks reais e checkout verificável, documentação alinhada com MVP |
| P0 | Reconciliar superproject anterior | Tooling e inventário recuperados; validar builds, Android Evidence CI e website antes de arquivar ([migração](migration.md)) |
| P0 | Backend local | [Probe de aceitação implementado](../contracts/odoo-local.md); fundação do repo de addons 20.0 aprovada em CI; implementar seed e ACLs; executar contra Odoo + PostgreSQL reais em ambiente descartável |
| P0 | Infra do estabelecimento | Stack de teste Odoo 20.0/PostgreSQL 16 e HTTPS loopback aprovados; validar TLS na LAN, configuração segura, persistência, backups e teste de restauração |
| P1 | Flutter local | Adaptador de transporte, descoberta/configuração segura, catálogo e mesas contra instância de teste |
| P1 | Operação escrita | Pedido sintético autorizado e idempotente; sem faturação ou pagamentos reais |
| P1 | Integração fiscal | Validar jurisdição/plano/API, mapear entidades, outbox, reconciliação e testes de falhas |
| P2 | Releases e fleet | Artefactos imutáveis, versões compatíveis, rollout, rollback e monitorização |

Não abrir vários backends redundantes. Começar pelo menor fluxo vertical verificável: consulta de catálogo/mesas Flutter → Odoo local de teste. Só evoluir para escritas e fiscal após os gates do ADR 0002.
