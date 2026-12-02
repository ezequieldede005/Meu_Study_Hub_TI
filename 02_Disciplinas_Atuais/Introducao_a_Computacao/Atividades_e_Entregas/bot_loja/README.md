# 👕 Bot de Vendas de Roupas para Telegram

Trabalho de faculdade: bot do Telegram para uma loja de roupas, com estruturas definidas e **separadas por setor**.
A documentação completa (requisitos, casos de uso e modelagem) está em [`docs/DOCUMENTACAO.md`](docs/DOCUMENTACAO.md).

## Setores

| Setor | Arquivo | O que faz |
|---|---|---|
| Menu | `setores/menu.py` | Boas-vindas e menu principal |
| Catálogo | `setores/catalogo.py` | Categorias, produtos, tamanhos e quantidade |
| Carrinho | `setores/carrinho.py` | Ver, remover itens e esvaziar |
| Pedidos | `setores/pedidos.py` | Checkout (endereço, pagamento, confirmação) e acompanhamento |
| Atendimento | `setores/atendimento.py` | FAQ e contato com atendente |
| Administração | `setores/admin.py` | Produtos, estoque e pedidos (só administradores) |

## Estrutura

```
bot_loja/
├── main.py            # inicia o bot e registra os setores
├── config.py          # lê token e admins do .env
├── database.py        # SQLite (6 tabelas)
├── setores/           # um módulo por setor
├── docs/DOCUMENTACAO.md
├── requirements.txt
├── .env.example
└── .gitignore
```

## Como rodar

1. **Crie o bot:** no Telegram, fale com **@BotFather**, envie `/newbot` e copie o token.
2. **Descubra seu ID:** fale com **@userinfobot** (será o ID de administrador).
3. **Instale:**
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows  (Linux/Mac: source venv/bin/activate)
   pip install -r requirements.txt
   ```
4. **Configure:** copie `.env.example` para `.env` e preencha `TELEGRAM_TOKEN` e `ADMIN_IDS`.
5. **Execute:** `python main.py` e abra o bot no Telegram com `/start`.

O banco `loja.db` é criado sozinho na primeira execução, já com 10 produtos de exemplo.

## Comandos

**Cliente:** `/start`, `/menu`, `/cancelar` (durante o checkout). O resto é por botões.

**Administrador:** `/admin` (lista tudo), `/listar`, `/novoproduto Nome | Categoria | Preço | Tamanhos | Estoque`,
`/estoque <id> <qtd>`, `/removerproduto <id>`, `/pedidos_admin`, `/status <id_pedido> <número>`, `/responder <id_cliente> <mensagem>`.
