# Reconciliação BotecoPRO → Boteco Pro

Baseline de origem: [BotecoPRO@ebd42db](https://github.com/marcelo-m7/BotecoPRO/tree/ebd42db4c2e9fa4fb1258c52fb07003a97fb03a7). O antigo repositório continua ativo e não foi alterado.

| Ativo | Decisão | Situação |
| --- | --- | --- |
| app e website | Preservar gitlinks, não atualizar implicitamente | Integrados |
| scripts/devtools, CLI, perfil Android e testes | Portar orchestration (não código Flutter), ajustar caminhos | Portados; testes Python no workspace |
| bootstrap shell + venv | Não duplicar; Python stdlib e bootstrap Git existentes | Substituídos por make bootstrap |
| Flutter CI antiga | Manter CI nativa do app; tooling de verificação disponível localmente | Build nativo no novo workspace ainda por validar |
| Android Evidence CI antiga | Reativar em runner descartável, só depois de validar a execução local/CI e privacidade | Pendente |
| Website CI antiga | Usar toolchain do repo website fixado (pnpm, não o npm legado); reconciliar CI e branch antes de alterar pin | Pendente |
| Arquitetura, domínio, offline e roadmap legado | Preservar histórico e referenciar documentação; separar alvo local do MVP direto | Parcial |
| Evidências reais/sanitizadas antigas | Não copiar imagens ou logs; manter referências de histórico | Mantido na origem |
| Addons e Compose Odoo 17 arquivados | Não reativar sem migração e testes Odoo 19 | Pendente (repo específico) |

**Não arquivar o superproject anterior:** preservar workflows em uso até validar paridade nativa/Android, os contratos e a estratégia de website. Não há migração de dados nem deploy.

## Próxima entrega

- Validar `make verify` com as versões do app fixado e evidência sintética num AVD dedicado.
- Reativar workflow Android com checkout fixado e isolamento. Rever retenção/segurança ANTES de qualquer upload de logs e capturas.
- Verificar website e versão de referência (sem atualizar gitlinks automaticamente).
- Recuperar o fluxo mínimo Odoo local em repositórios específicos. Os repos genéricos de infraestrutura/addons e os experimentos Odoo 17 não são componentes Boteco validados.
