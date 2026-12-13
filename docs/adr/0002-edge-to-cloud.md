# ADR 0002 — Evolução de Odoo Online direto para Edge-to-Cloud

Status: Proposto. A baseline direta continua em vigor até a validação da nova arquitetura.

## Decisão proposta

Separar app, website, addons Odoo e infraestrutura em unidades independentes, coordenadas pelo superproject. Preservar os commits existentes de app e website. Criar ou selecionar repositórios Odoo e infra específicos depois de auditar os candidatos; não reutilizar infraestrutura genérica sem verificar adequação.

Odoo local deverá oferecer a API de operação e preservar transações numa falha da Internet. A sincronização remota será assíncrona, com reconciliação. Manter um contrato de integração versionado e testar com dados sintéticos.

## Gates

- Demonstrar o fluxo operacional local e autorização de utilizadores.
- Validar isolamento por empresa/POS, falhas de rede, tentativas duplicadas e recuperação.
- Validar compatibilidade do Odoo Online e enquadramento fiscal antes de ativar escritas fiscais.
- Testar backups, restauração e atualização de addons.
- Aprovar migração da app e só então substituir a baseline direta.

Não é uma decisão de substituir ou desativar sistemas existentes em produção.
