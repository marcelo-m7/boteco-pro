# Contratos Boteco Pro

A baseline usa o contrato Odoo JSON-2 existente; consultar a [documentação arquitetural anterior](https://github.com/marcelo-m7/BotecoPRO/blob/main/docs/architecture/odoo-online-direct.md). O addon opcional fornece um contrato restrito de criação de comandas; a exposição permanece limitada à CI descartável.

Quando o addon local estiver disponível, documentar o contrato real da API (OpenAPI se REST), autorização, escopo empresa/POS, modelo de erro, IDs estáveis, versão e compatibilidade. Definir o esquema de evento da outbox em conjunto com o produtor e consumidor. Incluir testes de contrato, idempotência e reconciliação com dados sintéticos. Não publicar endpoints inventados como funcionais.

## Primeiro contrato local

[Gate Odoo 20 local](odoo-local.md) — probe read-only, fixture sintética de duas empresas e testes de isolamento. Implementado no superproject; execução contra Odoo real foi aprovada com fixture sintética de duas empresas e perfil de leitura, incluindo dez verificações negativas. O smoke do cliente Dart real foi aprovado em CI; a validação em dispositivo físico continua pendente.

[Gate de comandas controladas](odoo-draft.md) — criação e concorrência HTTPS aprovadas; reconciliação read-only em validação.
