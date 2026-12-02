"""SETOR 2 - Catálogo (RF02, RF03, RF04)."""
from telegram.ext import CallbackQueryHandler

import database as db
from setores.utils import botao, brl, btn_menu, esc, responder


async def categorias(update, context):
    cats = db.listar_categorias()
    teclado = [[botao(c["nome"], f"cat:{c['id']}")] for c in cats] + [btn_menu()]
    await responder(update, "👕 <b>Catálogo</b>\nEscolha uma categoria:", teclado)


async def produtos(update, context):
    id_cat = int(update.callback_query.data.split(":")[1])
    prods = db.listar_produtos(id_cat)
    teclado = [
        [botao(f"{p['nome']} - {brl(p['preco'])}" + ("" if p["estoque"] > 0 else " (esgotado)"), f"prod:{p['id']}")]
        for p in prods
    ]
    teclado += [[botao("⬅️ Categorias", "cats")], btn_menu()]
    await responder(update, "Escolha um produto:", teclado)


async def produto(update, context):
    p = db.get_produto(int(update.callback_query.data.split(":")[1]))
    if not p:
        await responder(update, "Produto indisponível.", [[botao("⬅️ Categorias", "cats")], btn_menu()])
        return
    texto = (
        f"<b>{esc(p['nome'])}</b>\n{esc(p['descricao'] or '')}\n\n"
        f"💰 {brl(p['preco'])}\n📏 Tamanhos: {esc(p['tamanhos'])}\n📦 Em estoque: {p['estoque']}"
    )
    teclado = []
    if p["estoque"] > 0:
        texto += "\n\nEscolha o tamanho:"
        tams = [t.strip() for t in p["tamanhos"].split(",") if t.strip()]
        teclado.append([botao(t, f"tam:{p['id']}:{t}") for t in tams])
    else:
        texto += "\n\n❌ Produto esgotado."
    teclado += [[botao("⬅️ Categorias", "cats")], btn_menu()]
    await responder(update, texto, teclado)


async def escolher_quantidade(update, context):
    _, id_prod, tam = update.callback_query.data.split(":", 2)
    p = db.get_produto(int(id_prod))
    if not p or p["estoque"] <= 0:
        await responder(update, "Produto esgotado.", [btn_menu()])
        return
    qtds = range(1, min(3, p["estoque"]) + 1)
    teclado = [[botao(f"{n}x", f"qtd:{id_prod}:{tam}:{n}") for n in qtds], [botao("⬅️ Voltar", f"prod:{id_prod}")]]
    await responder(update, f"<b>{esc(p['nome'])}</b> - tamanho <b>{esc(tam)}</b>\nQuantas unidades?", teclado)


async def adicionar(update, context):
    _, id_prod, tam, qtd = update.callback_query.data.split(":")
    ok, msg = db.add_carrinho(update.effective_user.id, int(id_prod), tam, int(qtd))
    teclado = [
        [botao("🛒 Ver carrinho", "carrinho")],
        [botao("👕 Continuar comprando", "cats")],
        btn_menu(),
    ]
    await responder(update, ("✅ " if ok else "⚠️ ") + esc(msg), teclado)


def registrar(app):
    app.add_handler(CallbackQueryHandler(categorias, pattern="^cats$"))
    app.add_handler(CallbackQueryHandler(produtos, pattern=r"^cat:\d+$"))
    app.add_handler(CallbackQueryHandler(produto, pattern=r"^prod:\d+$"))
    app.add_handler(CallbackQueryHandler(escolher_quantidade, pattern=r"^tam:\d+:"))
    app.add_handler(CallbackQueryHandler(adicionar, pattern=r"^qtd:\d+:"))
