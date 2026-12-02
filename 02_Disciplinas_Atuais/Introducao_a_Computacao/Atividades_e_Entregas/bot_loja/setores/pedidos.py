"""SETOR 4 - Pedidos: checkout (RF07, RF08) e acompanhamento (RF09)."""
from telegram.ext import (CallbackQueryHandler, CommandHandler, ConversationHandler, MessageHandler, filters)

import database as db
from setores.menu import mostrar_menu
from setores.utils import botao, brl, btn_menu, esc, responder

ENDERECO, PAGAMENTO, CONFIRMA = range(3)
FORMAS = ["Pix", "Cartão de crédito", "Boleto"]
ICONE = {"Aguardando pagamento": "⏳", "Pago": "💳", "Enviado": "🚚", "Entregue": "✅", "Cancelado": "❌"}


# ------------------------------------------------------------- checkout
async def iniciar(update, context):
    if not db.ver_carrinho(update.effective_user.id):  # RN02
        await responder(update, "⚠️ Seu carrinho está vazio.", [[botao("👕 Ver catálogo", "cats")], btn_menu()])
        return ConversationHandler.END
    await responder(update, "📍 Envie o <b>endereço de entrega</b> (rua, número, bairro, cidade e CEP).\n\nPara cancelar: /cancelar")
    return ENDERECO


async def receber_endereco(update, context):
    texto = update.message.text.strip()
    if len(texto) < 10:
        await update.message.reply_text("Endereço muito curto. Envie rua, número, bairro, cidade e CEP:")
        return ENDERECO
    context.user_data["endereco"] = texto
    teclado = [[botao(f, f"pag:{f}")] for f in FORMAS]
    await update.message.reply_text("💳 Escolha a forma de pagamento:", reply_markup=_markup(teclado))
    return PAGAMENTO


async def escolher_pagamento(update, context):
    forma = update.callback_query.data.split(":", 1)[1]
    context.user_data["pagamento"] = forma
    itens = db.ver_carrinho(update.effective_user.id)
    total = sum(i["quantidade"] * i["preco"] for i in itens)
    linhas = "\n".join(f"• {i['quantidade']}x {esc(i['nome'])} (tam. {esc(i['tamanho'])})" for i in itens)
    texto = (
        f"📝 <b>Resumo do pedido</b>\n\n{linhas}\n\n<b>Total: {brl(total)}</b>\n"
        f"📍 {esc(context.user_data['endereco'])}\n💳 {esc(forma)}\n\nConfirmar?"
    )
    await responder(update, texto, [[botao("✅ Confirmar", "conf:sim"), botao("❌ Cancelar", "conf:nao")]])
    return CONFIRMA


async def confirmar(update, context):
    if update.callback_query.data == "conf:nao":
        await responder(update, "Pedido cancelado. Seu carrinho foi mantido.", [[botao("🛒 Ver carrinho", "carrinho")], btn_menu()])
        return ConversationHandler.END
    ok, res = db.criar_pedido(update.effective_user.id, context.user_data["endereco"], context.user_data["pagamento"])
    if not ok:
        await responder(update, f"⚠️ {esc(res)}", [[botao("🛒 Ver carrinho", "carrinho")], btn_menu()])
        return ConversationHandler.END
    texto = (
        f"🎉 <b>Pedido #{res} registrado!</b>\n\nStatus: ⏳ Aguardando pagamento.\n"
        "(Pagamento simulado neste trabalho: a loja atualizará o status do pedido.)"
    )
    await responder(update, texto, [[botao("📦 Meus pedidos", "pedidos")], btn_menu()])
    return ConversationHandler.END


async def cancelar(update, context):
    await update.message.reply_text("Operação cancelada. Use /menu para voltar.")
    return ConversationHandler.END


async def sair_para_menu(update, context):
    await mostrar_menu(update, context)
    return ConversationHandler.END


def _markup(teclado):
    from telegram import InlineKeyboardMarkup
    return InlineKeyboardMarkup(teclado)


# ------------------------------------------------------------- acompanhamento
async def meus_pedidos(update, context):
    peds = db.listar_pedidos_cliente(update.effective_user.id)
    if not peds:
        await responder(update, "📦 Você ainda não fez pedidos.", [[botao("👕 Ver catálogo", "cats")], btn_menu()])
        return
    teclado = [[botao(f"#{p['id']} - {ICONE[p['status']]} {p['status']} - {brl(p['total'])}", f"ped:{p['id']}")] for p in peds]
    await responder(update, "📦 <b>Seus pedidos</b>", teclado + [btn_menu()])


def texto_pedido(p):
    itens = db.itens_pedido(p["id"])
    linhas = "\n".join(f"• {i['quantidade']}x {esc(i['nome'])} (tam. {esc(i['tamanho'])}) - {brl(i['preco_unitario'])}" for i in itens)
    return (
        f"📦 <b>Pedido #{p['id']}</b>\nData: {p['data_pedido']}\nStatus: {ICONE[p['status']]} {p['status']}\n\n{linhas}\n\n"
        f"<b>Total: {brl(p['total'])}</b>\n💳 {esc(p['forma_pagamento'])}\n📍 {esc(p['endereco'])}"
    )


async def detalhe(update, context):
    p = db.get_pedido(int(update.callback_query.data.split(":")[1]))
    if not p or p["id_cliente"] != update.effective_user.id:
        await responder(update, "Pedido não encontrado.", [btn_menu()])
        return
    await responder(update, texto_pedido(p), [[botao("⬅️ Meus pedidos", "pedidos")], btn_menu()])


def registrar(app):
    # A conversa de checkout precisa ser registrada ANTES dos demais handlers.
    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(iniciar, pattern="^finalizar$")],
        states={
            ENDERECO: [MessageHandler(filters.TEXT & ~filters.COMMAND, receber_endereco)],
            PAGAMENTO: [CallbackQueryHandler(escolher_pagamento, pattern="^pag:")],
            CONFIRMA: [CallbackQueryHandler(confirmar, pattern="^conf:")],
        },
        fallbacks=[
            CommandHandler("cancelar", cancelar),
            CommandHandler(["start", "menu"], sair_para_menu),
            CallbackQueryHandler(sair_para_menu, pattern="^menu$"),
        ],
    ))
    app.add_handler(CallbackQueryHandler(meus_pedidos, pattern="^pedidos$"))
    app.add_handler(CallbackQueryHandler(detalhe, pattern=r"^ped:\d+$"))
