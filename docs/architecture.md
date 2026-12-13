# Arquitetura Boteco Pro

## Atual — baseline preservada

Flutter nativo → HTTPS/JSON-2 → Odoo Online. O MVP existente consulta identidade, empresas, POS, catálogo e mesas; conserva snapshot e comanda não fiscal localmente. O website é independente. Ver [arquitetura anterior](https://github.com/marcelo-m7/BotecoPRO/blob/main/docs/architecture/odoo-online-direct.md). A integração aqui não altera o comportamento.

## Alvo — Edge-to-Cloud (proposta)

```mermaid
flowchart TD
  A[Flutter / dispositivos] -->|API autenticada na LAN| B[Odoo local + addons]
  B --> C[(PostgreSQL local)]
  B --> D[Outbox persistente]
  D -->|HTTPS e reconciliação| E[Odoo Online]
  W[Website] 
```

| Domínio | Fonte de verdade proposta |
| --- | --- |
| Sessões, mesas, pedidos, catálogo e stock operacional | Odoo local |
| Estado da sincronização | Odoo local |
| Documentos fiscais | Sistema autorizado a emitir, a definir por jurisdição |
| Contabilidade | Odoo Online, conforme contrato e política fiscal |

Odoo local é uma unidade de operação por estabelecimento (hipótese inicial); validar topologia multiestabelecimento antes de provisionar. Flutter não recalcula regras fiscais, nem guarda credenciais administrativas. A API deverá usar sessões/tokens de privilégio mínimo, TLS confiável, autorização por empresa/POS e isolamento de dados. Operação sem Internet pressupõe LAN e servidor local disponíveis; perda também da LAN exige uma política distinta.

## Limites e transição

Preservar MVP direto em modo explicitamente separado enquanto a integração local é desenvolvida e validada. Usar modelos nativos Odoo; evitar backend paralelo, duplicação de stock ou contabilidade. A outbox deve gravar evento e operação na mesma transação; retries com backoff, chave idempotente, reconciliação e estados de falha visíveis. Não reenviar uma escrita ambígua sem verificar o resultado remoto. Nunca assumir que entrega exatamente uma vez é garantida.

Odoo Online não é destino para instalar addons Python arbitrários. Validar plano/API, permissões e operações suportadas numa instância de testes. Não enviar credenciais ao Flutter para sincronização fiscal; o adaptador fica no servidor local. Separar contabilização, emissão fiscal e pagamento.

Nenhuma venda, pagamento, escrita contabilística ou emissão fiscal real será ativada apenas por integrar este superproject.

## Baseline de versões

Odoo Community 20.0 + PostgreSQL >=16 no estabelecimento; Odoo Online Enterprise SaaS 20.x como destino fiscal remoto. Separar credenciais, identidades e bases. A localização fiscal, moeda e empresa remotas precisam de mapeamento e validação; não publicar configuração real nem habilitar escritas até concluir os gates. A versão SaaS menor não equivale a uma instalação local idêntica.
