"""SETOR 1 - Menu principal (RF01)."""
from telegram.ext import CallbackQueryHandler, CommandHandler

import database as db
from config import LOJA_NOME
from setores.utils import botao, esc, responder


async def registrar_cliente(update, context):
    """Roda antes de qualquer handler: garante que o cliente existe no banco."""
    u = update.effective_user
    if u:
        db.registrar_cliente(u.id, u.full_name, u.username)


async def mostrar_menu(update, context):
    u = update.effective_user
    teclado = [
        [botao("👕 Ver catálogo", "cats")],
        [botao("🛒 Meu carrinho", "carrinho")],
        [botao("📦 Meus pedidos", "pedidos")],
        [botao("💬 Ajuda e atendimento", "ajuda")],
    ]
    await responder(
        update,
        f"👋 Olá, <b>{esc(u.first_name)}</b>! Bem-vindo(a) à <b>{esc(LOJA_NOME)}</b>.\nEscolha uma opção:",
        teclado,
    )


def registrar(app):
    app.add_handler(CommandHandler(["start", "menu"], mostrar_menu))
    app.add_handler(CallbackQueryHandler(mostrar_menu, pattern="^menu$"))
