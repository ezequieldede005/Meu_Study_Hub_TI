"""SETOR 3 - Carrinho (RF05, RF06)."""
from telegram.ext import CallbackQueryHandler

import database as db
from setores.utils import botao, brl, btn_menu, esc, responder


async def ver(update, context):
    itens = db.ver_carrinho(update.effective_user.id)
    if not itens:
        await responder(update, "🛒 Seu carrinho está vazio.", [[botao("👕 Ver catálogo", "cats")], btn_menu()])
        return
    linhas, total = [], 0.0
    for i in itens:
        sub = i["quantidade"] * i["preco"]
        total += sub
        linhas.append(f"• {i['quantidade']}x {esc(i['nome'])} (tam. {esc(i['tamanho'])}) - {brl(sub)}")
    texto = "🛒 <b>Seu carrinho</b>\n\n" + "\n".join(linhas) + f"\n\n<b>Total: {brl(total)}</b>"
    teclado = [[botao(f"❌ Remover {i['nome']} ({i['tamanho']})", f"rm:{i['id']}")] for i in itens]
    teclado += [
        [botao("✅ Finalizar pedido", "finalizar")],
        [botao("🗑 Esvaziar carrinho", "limpar")],
        [botao("👕 Continuar comprando", "cats")],
        btn_menu(),
    ]
    await responder(update, texto, teclado)


async def remover(update, context):
    db.remover_item(update.effective_user.id, int(update.callback_query.data.split(":")[1]))
    await ver(update, context)


async def limpar(update, context):
    db.esvaziar_carrinho(update.effective_user.id)
    await ver(update, context)


def registrar(app):
    app.add_handler(CallbackQueryHandler(ver, pattern="^carrinho$"))
    app.add_handler(CallbackQueryHandler(remover, pattern=r"^rm:\d+$"))
    app.add_handler(CallbackQueryHandler(limpar, pattern="^limpar$"))
