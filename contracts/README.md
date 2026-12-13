# Contratos Boteco Pro

A baseline usa o contrato Odoo JSON-2 existente; consultar a [documentação arquitetural anterior](https://github.com/marcelo-m7/BotecoPRO/blob/main/docs/architecture/odoo-online-direct.md). Não existe ainda API customizada local implementada.

Quando o addon local estiver disponível, documentar o contrato real da API (OpenAPI se REST), autorização, escopo empresa/POS, modelo de erro, IDs estáveis, versão e compatibilidade. Definir o esquema de evento da outbox em conjunto com o produtor e consumidor. Incluir testes de contrato, idempotência e reconciliação com dados sintéticos. Não publicar endpoints inventados como funcionais.
