# Documentação - Bot de Vendas de Roupas (Telegram)

## 1. Introdução

**Sistema:** bot de Telegram para venda de roupas.
**Objetivo:** permitir que clientes consultem o catálogo, montem o carrinho e finalizem pedidos pelo Telegram, e que o dono gerencie produtos, estoque e pedidos.

**Atores**
- **Cliente:** usuário comum do Telegram.
- **Administrador:** dono da loja, identificado pelo ID do Telegram (`ADMIN_IDS`).

**Tecnologias:** Python 3.10+, python-telegram-bot (Bot API oficial), SQLite.

## 2. Requisitos funcionais

| ID | Requisito | Setor | Implementação |
|---|---|---|---|
| RF01 | Exibir menu principal com botões ao receber `/start` | Menu | `menu.py` |
| RF02 | Listar categorias de roupas | Catálogo | `catalogo.categorias` |
| RF03 | Exibir produtos com nome, preço, tamanhos e estoque | Catálogo | `catalogo.produtos/produto` |
| RF04 | Adicionar produto ao carrinho com tamanho e quantidade | Carrinho | `catalogo.adicionar` |
| RF05 | Visualizar carrinho com subtotal e total | Carrinho | `carrinho.ver` |
| RF06 | Remover itens ou esvaziar o carrinho | Carrinho | `carrinho.remover/limpar` |
| RF07 | Finalizar pedido informando endereço e pagamento | Pedidos | `pedidos.py` (ConversationHandler) |
| RF08 | Registrar o pedido e dar baixa no estoque | Pedidos | `database.criar_pedido` |
| RF09 | Consultar pedidos e status | Pedidos | `pedidos.meus_pedidos/detalhe` |
| RF10 | Responder perguntas frequentes | Atendimento | `atendimento.faq` |
| RF11 | Solicitar atendente humano | Atendimento | `atendimento.atendente` + `/responder` |
| RF12 | Cadastrar, editar e remover produtos | Admin | `/novoproduto`, `/removerproduto` |
| RF13 | Atualizar estoque | Admin | `/estoque` |
| RF14 | Listar pedidos e alterar status | Admin | `/pedidos_admin`, `/status` |
| RF15 | Restringir comandos de administração a IDs autorizados | Admin | decorator `somente_admin` |

## 3. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF01 | Resposta em até 3 segundos nas interações comuns |
| RNF02 | Uso da API oficial do Telegram (Bot API) |
| RNF03 | Dados armazenados em SQLite |
| RNF04 | Token fora do código-fonte (arquivo `.env`, ignorado pelo Git) |
| RNF05 | Código modular, com um arquivo por setor |
| RNF06 | Interface por botões inline, adequada ao celular |
| RNF07 | Entradas inválidas tratadas com mensagens claras |
| RNF08 | Compatível com Windows, Linux e Mac (Python 3.10+) |

## 4. Regras de negócio

| ID | Regra | Onde é aplicada |
|---|---|---|
| RN01 | Não é possível adicionar ao carrinho mais unidades que o estoque | `database.add_carrinho` |
| RN02 | Pedido só pode ser finalizado com pelo menos 1 item | `database.criar_pedido` |
| RN03 | O estoque só é reduzido após a confirmação do pedido | `database.criar_pedido` |
| RN04 | Status: Aguardando pagamento → Pago → Enviado → Entregue (ou Cancelado) | `database.STATUS` |
| RN05 | Só o administrador altera produtos e status de pedidos | `somente_admin` |
| RN06 | Pedido cancelado devolve os itens ao estoque | `database.atualizar_status` |

## 5. Casos de uso

```mermaid
flowchart LR
    C([Cliente]) --> UC1(Ver catálogo)
    C --> UC2(Gerenciar carrinho)
    C --> UC3(Finalizar pedido)
    C --> UC4(Consultar pedidos)
    C --> UC5(Ajuda / atendente)
    UC3 -. inclui .-> UC3a(Informar endereço)
    UC3 -. inclui .-> UC3b(Escolher pagamento)
    A([Administrador]) --> UC6(Gerenciar produtos)
    A --> UC7(Atualizar estoque)
    A --> UC8(Gerenciar pedidos)
    UC8 -. inclui .-> UC8a(Alterar status)
    A --> UC5
```

### UC "Finalizar pedido"

| Campo | Descrição |
|---|---|
| Ator | Cliente |
| Pré-condição | Carrinho com ao menos 1 item |
| Fluxo principal | 1. Cliente clica em "Finalizar pedido". 2. Bot pede o endereço. 3. Cliente informa. 4. Bot pede a forma de pagamento. 5. Cliente escolhe. 6. Bot exibe o resumo e pede confirmação. 7. Cliente confirma. 8. Bot registra o pedido e informa o número. |
| Fluxo alternativo | No passo 7 o cliente cancela e o carrinho é mantido |
| Exceções | Endereço curto demais: o bot pede de novo. Item sem estoque: o bot avisa e não cria o pedido |
| Pós-condição | Pedido salvo, estoque atualizado, carrinho esvaziado |

## 6. Modelagem de dados

### 6.1 Modelo conceitual / lógico (DER)

```mermaid
erDiagram
    CLIENTE ||--o{ PEDIDO : faz
    CLIENTE ||--o{ ITEM_CARRINHO : possui
    CATEGORIA ||--o{ PRODUTO : agrupa
    PRODUTO ||--o{ ITEM_CARRINHO : "aparece em"
    PRODUTO ||--o{ ITEM_PEDIDO : "aparece em"
    PEDIDO ||--|{ ITEM_PEDIDO : contem

    CLIENTE { int id_telegram PK
        string nome
        string username
        datetime data_cadastro }
    CATEGORIA { int id PK
        string nome }
    PRODUTO { int id PK
        string nome
        string descricao
        float preco
        string tamanhos
        int estoque
        int ativo
        int id_categoria FK }
    ITEM_CARRINHO { int id PK
        int id_cliente FK
        int id_produto FK
        string tamanho
        int quantidade }
    PEDIDO { int id PK
        int id_cliente FK
        string endereco
        string forma_pagamento
        string status
        float total
        datetime data_pedido }
    ITEM_PEDIDO { int id PK
        int id_pedido FK
        int id_produto FK
        string tamanho
        int quantidade
        float preco_unitario }
```

### 6.2 Modelo físico

O script SQL completo (6 tabelas, chaves primárias/estrangeiras e `CHECK`s) está em [`database.py`](../database.py), constante `SCHEMA`.

**Decisões de modelagem**
- `item_pedido.preco_unitario` guarda o preço no momento da compra, para que mudanças futuras de preço não alterem pedidos antigos.
- `produto.ativo` faz a exclusão lógica, preservando o histórico dos pedidos que citam o produto.
- `cliente.id_telegram` é a chave primária, pois o Telegram já fornece um ID único por usuário.

## 7. Modelagem do fluxo e da arquitetura

### 7.1 Fluxo de compra

```mermaid
flowchart TD
    A([/start]) --> B[Menu principal]
    B --> C[Catálogo: categorias]
    C --> D[Produtos da categoria]
    D --> E[Tamanho e quantidade]
    E --> F{Estoque suficiente?}
    F -- não --> D
    F -- sim --> G[Carrinho]
    G --> H[Finalizar: endereço]
    H --> I[Forma de pagamento]
    I --> J[Resumo e confirmação]
    J -- cancelar --> G
    J -- confirmar --> K[(Pedido gravado, estoque baixado)]
    K --> L[Acompanhar em Meus pedidos]
```

### 7.2 Arquitetura em camadas

```mermaid
flowchart TB
    U[Telegram - cliente/admin] --> I[Interface: botões e comandos]
    I --> S[Lógica: setores/ menu, catálogo, carrinho, pedidos, atendimento, admin]
    S --> D[Dados: database.py]
    D --> DB[(SQLite loja.db)]
```

## 8. Plano de testes

| # | Teste | Resultado esperado |
|---|---|---|
| T01 | `/start` | Menu com 4 botões (RF01) |
| T02 | Catálogo → categoria → produto | Lista com nome, preço, tamanhos, estoque (RF02/RF03) |
| T03 | Adicionar 2 unidades ao carrinho | Mensagem de confirmação e itens no carrinho (RF04/RF05) |
| T04 | Adicionar mais unidades que o estoque | Aviso de estoque insuficiente (RN01) |
| T05 | Finalizar com carrinho vazio | Aviso de carrinho vazio (RN02) |
| T06 | Checkout completo | Pedido criado, estoque reduzido, carrinho vazio (RF07/RF08/RN03) |
| T07 | Meus pedidos | Pedido listado com status (RF09) |
| T08 | Admin: `/novoproduto`, `/estoque`, `/status` | Dados atualizados; cliente é notificado do novo status (RF12-RF14) |
| T09 | Cliente comum envia `/admin` | "Comando restrito ao administrador" (RF15) |
| T10 | Admin cancela pedido (`/status <id> 5`) | Itens voltam ao estoque (RN06) |

**Testes automatizados já executados na camada de dados:** RN01, RN02, RN03 e RN06 passaram (cadastro de cliente, carrinho, pedido, baixa e devolução de estoque, exclusão lógica) e o app foi montado com todos os handlers sem erros.
