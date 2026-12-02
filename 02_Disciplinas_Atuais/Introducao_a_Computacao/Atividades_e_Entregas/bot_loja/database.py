"""Camada de dados (SQLite) - modelo físico descrito em docs/DOCUMENTACAO.md."""
import sqlite3
from contextlib import contextmanager

from config import DB_PATH

# RN04
STATUS = ["Aguardando pagamento", "Pago", "Enviado", "Entregue", "Cancelado"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS cliente (
    id_telegram INTEGER PRIMARY KEY,
    nome TEXT NOT NULL,
    username TEXT,
    data_cadastro TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS categoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS produto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    descricao TEXT,
    preco REAL NOT NULL CHECK (preco >= 0),
    tamanhos TEXT NOT NULL,
    estoque INTEGER NOT NULL DEFAULT 0 CHECK (estoque >= 0),
    ativo INTEGER NOT NULL DEFAULT 1,
    id_categoria INTEGER NOT NULL,
    FOREIGN KEY (id_categoria) REFERENCES categoria(id)
);
CREATE TABLE IF NOT EXISTS item_carrinho (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente INTEGER NOT NULL,
    id_produto INTEGER NOT NULL,
    tamanho TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    FOREIGN KEY (id_cliente) REFERENCES cliente(id_telegram),
    FOREIGN KEY (id_produto) REFERENCES produto(id)
);
CREATE TABLE IF NOT EXISTS pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente INTEGER NOT NULL,
    endereco TEXT NOT NULL,
    forma_pagamento TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Aguardando pagamento',
    total REAL NOT NULL,
    data_pedido TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_cliente) REFERENCES cliente(id_telegram)
);
CREATE TABLE IF NOT EXISTS item_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_pedido INTEGER NOT NULL,
    id_produto INTEGER NOT NULL,
    tamanho TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario REAL NOT NULL,
    FOREIGN KEY (id_pedido) REFERENCES pedido(id),
    FOREIGN KEY (id_produto) REFERENCES produto(id)
);
"""

PRODUTOS_EXEMPLO = [
    ("Camiseta Básica Branca", "Algodão, corte regular", 49.90, "P,M,G,GG", 20, "Camisetas"),
    ("Camiseta Oversized Preta", "Algodão pesado, caimento solto", 79.90, "P,M,G", 15, "Camisetas"),
    ("Camiseta Estampada Surf", "Estampa frontal", 69.90, "M,G,GG", 12, "Camisetas"),
    ("Calça Jeans Slim", "Jeans com elastano", 159.90, "38,40,42,44", 10, "Calças"),
    ("Calça Jogger Cinza", "Moletom leve", 119.90, "P,M,G", 14, "Calças"),
    ("Calça Sarja Bege", "Sarja com bolsos", 139.90, "38,40,42", 8, "Calças"),
    ("Vestido Floral Midi", "Viscose estampada", 189.90, "P,M,G", 9, "Vestidos"),
    ("Vestido Preto Básico", "Malha canelada", 149.90, "P,M,G", 11, "Vestidos"),
    ("Moletom Canguru Cinza", "Com capuz e bolso", 199.90, "M,G,GG", 7, "Agasalhos"),
    ("Jaqueta Corta-Vento", "Impermeável leve", 229.90, "P,M,G", 6, "Agasalhos"),
]


@contextmanager
def conexao():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def criar_tabelas():
    with conexao() as c:
        c.executescript(SCHEMA)
        if c.execute("SELECT COUNT(*) FROM produto").fetchone()[0] == 0:
            for nome, desc, preco, tams, est, cat in PRODUTOS_EXEMPLO:
                _inserir_produto(c, nome, desc, preco, tams, est, cat)


# ---------------------------------------------------------------- clientes
def registrar_cliente(id_telegram, nome, username):
    with conexao() as c:
        c.execute(
            "INSERT INTO cliente (id_telegram, nome, username) VALUES (?, ?, ?) "
            "ON CONFLICT(id_telegram) DO UPDATE SET nome=excluded.nome, username=excluded.username",
            (id_telegram, nome, username),
        )


def get_cliente(id_telegram):
    with conexao() as c:
        return c.execute("SELECT * FROM cliente WHERE id_telegram=?", (id_telegram,)).fetchone()


# ---------------------------------------------------------------- catálogo
def listar_categorias():
    with conexao() as c:
        return c.execute(
            "SELECT DISTINCT cat.id, cat.nome FROM categoria cat "
            "JOIN produto p ON p.id_categoria = cat.id WHERE p.ativo = 1 ORDER BY cat.nome"
        ).fetchall()


def listar_produtos(id_categoria):
    with conexao() as c:
        return c.execute(
            "SELECT * FROM produto WHERE id_categoria=? AND ativo=1 ORDER BY nome", (id_categoria,)
        ).fetchall()


def get_produto(id_produto):
    with conexao() as c:
        return c.execute("SELECT * FROM produto WHERE id=? AND ativo=1", (id_produto,)).fetchone()


# ---------------------------------------------------------------- carrinho
def add_carrinho(id_cliente, id_produto, tamanho, qtd):
    """RN01: quantidade total do produto no carrinho não pode passar do estoque."""
    with conexao() as c:
        p = c.execute("SELECT * FROM produto WHERE id=? AND ativo=1", (id_produto,)).fetchone()
        if not p:
            return False, "Produto não encontrado."
        no_carrinho = c.execute(
            "SELECT COALESCE(SUM(quantidade),0) FROM item_carrinho WHERE id_cliente=? AND id_produto=?",
            (id_cliente, id_produto),
        ).fetchone()[0]
        if no_carrinho + qtd > p["estoque"]:
            disp = max(p["estoque"] - no_carrinho, 0)
            return False, f"Estoque insuficiente. Você ainda pode adicionar {disp} unidade(s) deste produto."
        existente = c.execute(
            "SELECT id FROM item_carrinho WHERE id_cliente=? AND id_produto=? AND tamanho=?",
            (id_cliente, id_produto, tamanho),
        ).fetchone()
        if existente:
            c.execute("UPDATE item_carrinho SET quantidade = quantidade + ? WHERE id=?", (qtd, existente["id"]))
        else:
            c.execute(
                "INSERT INTO item_carrinho (id_cliente, id_produto, tamanho, quantidade) VALUES (?,?,?,?)",
                (id_cliente, id_produto, tamanho, qtd),
            )
        return True, f"{qtd}x {p['nome']} (tam. {tamanho}) adicionado ao carrinho."


def ver_carrinho(id_cliente):
    with conexao() as c:
        return c.execute(
            "SELECT i.id, i.tamanho, i.quantidade, p.nome, p.preco, p.estoque "
            "FROM item_carrinho i JOIN produto p ON p.id = i.id_produto "
            "WHERE i.id_cliente=? ORDER BY i.id",
            (id_cliente,),
        ).fetchall()


def remover_item(id_cliente, id_item):
    with conexao() as c:
        c.execute("DELETE FROM item_carrinho WHERE id=? AND id_cliente=?", (id_item, id_cliente))


def esvaziar_carrinho(id_cliente):
    with conexao() as c:
        c.execute("DELETE FROM item_carrinho WHERE id_cliente=?", (id_cliente,))


# ---------------------------------------------------------------- pedidos
def criar_pedido(id_cliente, endereco, pagamento):
    """RN02 (carrinho não vazio) e RN03 (baixa de estoque só ao confirmar)."""
    with conexao() as c:
        itens = c.execute(
            "SELECT i.id_produto, i.tamanho, i.quantidade, p.nome, p.preco, p.estoque "
            "FROM item_carrinho i JOIN produto p ON p.id = i.id_produto WHERE i.id_cliente=?",
            (id_cliente,),
        ).fetchall()
        if not itens:
            return False, "Seu carrinho está vazio."
        for i in itens:
            if i["quantidade"] > i["estoque"]:
                return False, f"Estoque insuficiente de {i['nome']}. Ajuste seu carrinho e tente de novo."
        total = sum(i["quantidade"] * i["preco"] for i in itens)
        cur = c.execute(
            "INSERT INTO pedido (id_cliente, endereco, forma_pagamento, total) VALUES (?,?,?,?)",
            (id_cliente, endereco, pagamento, total),
        )
        id_pedido = cur.lastrowid
        for i in itens:
            c.execute(
                "INSERT INTO item_pedido (id_pedido, id_produto, tamanho, quantidade, preco_unitario) "
                "VALUES (?,?,?,?,?)",
                (id_pedido, i["id_produto"], i["tamanho"], i["quantidade"], i["preco"]),
            )
            c.execute("UPDATE produto SET estoque = estoque - ? WHERE id=?", (i["quantidade"], i["id_produto"]))
        c.execute("DELETE FROM item_carrinho WHERE id_cliente=?", (id_cliente,))
        return True, id_pedido


def listar_pedidos_cliente(id_cliente):
    with conexao() as c:
        return c.execute(
            "SELECT * FROM pedido WHERE id_cliente=? ORDER BY id DESC LIMIT 10", (id_cliente,)
        ).fetchall()


def get_pedido(id_pedido):
    with conexao() as c:
        return c.execute("SELECT * FROM pedido WHERE id=?", (id_pedido,)).fetchone()


def itens_pedido(id_pedido):
    with conexao() as c:
        return c.execute(
            "SELECT ip.*, p.nome FROM item_pedido ip JOIN produto p ON p.id = ip.id_produto "
            "WHERE ip.id_pedido=?",
            (id_pedido,),
        ).fetchall()


# ---------------------------------------------------------------- admin
def _inserir_produto(c, nome, descricao, preco, tamanhos, estoque, categoria):
    c.execute("INSERT OR IGNORE INTO categoria (nome) VALUES (?)", (categoria,))
    id_cat = c.execute("SELECT id FROM categoria WHERE nome=?", (categoria,)).fetchone()[0]
    cur = c.execute(
        "INSERT INTO produto (nome, descricao, preco, tamanhos, estoque, id_categoria) VALUES (?,?,?,?,?,?)",
        (nome, descricao, preco, tamanhos, estoque, id_cat),
    )
    return cur.lastrowid


def criar_produto(nome, categoria, preco, tamanhos, estoque, descricao=""):
    with conexao() as c:
        return _inserir_produto(c, nome, descricao, preco, tamanhos, estoque, categoria)


def atualizar_estoque(id_produto, quantidade):
    with conexao() as c:
        cur = c.execute("UPDATE produto SET estoque=? WHERE id=? AND ativo=1", (quantidade, id_produto))
        return cur.rowcount > 0


def remover_produto(id_produto):
    """Exclusão lógica: preserva o histórico dos pedidos antigos."""
    with conexao() as c:
        cur = c.execute("UPDATE produto SET ativo=0 WHERE id=? AND ativo=1", (id_produto,))
        c.execute("DELETE FROM item_carrinho WHERE id_produto=?", (id_produto,))
        return cur.rowcount > 0


def listar_todos_produtos():
    with conexao() as c:
        return c.execute(
            "SELECT p.*, cat.nome AS categoria FROM produto p JOIN categoria cat ON cat.id = p.id_categoria "
            "WHERE p.ativo=1 ORDER BY p.id"
        ).fetchall()


def listar_pedidos_admin(limite=20):
    with conexao() as c:
        return c.execute(
            "SELECT pe.*, cl.nome AS cliente FROM pedido pe JOIN cliente cl ON cl.id_telegram = pe.id_cliente "
            "ORDER BY pe.id DESC LIMIT ?",
            (limite,),
        ).fetchall()


def atualizar_status(id_pedido, novo_status):
    """Se o pedido for cancelado, devolve os itens ao estoque."""
    with conexao() as c:
        ped = c.execute("SELECT * FROM pedido WHERE id=?", (id_pedido,)).fetchone()
        if not ped:
            return None
        if novo_status == "Cancelado" and ped["status"] != "Cancelado":
            for i in c.execute("SELECT * FROM item_pedido WHERE id_pedido=?", (id_pedido,)).fetchall():
                c.execute("UPDATE produto SET estoque = estoque + ? WHERE id=?", (i["quantidade"], i["id_produto"]))
        c.execute("UPDATE pedido SET status=? WHERE id=?", (novo_status, id_pedido))
        return ped["id_cliente"]
