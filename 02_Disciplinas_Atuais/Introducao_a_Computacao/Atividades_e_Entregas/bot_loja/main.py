"""Ponto de entrada do bot. Execute: python main.py"""
import logging

from telegram import Update
from telegram.ext import ApplicationBuilder, TypeHandler

import config
import database as db
from setores import admin, atendimento, carrinho, catalogo, menu, pedidos

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)


def criar_app():
    if not config.TOKEN:
        raise SystemExit("Defina TELEGRAM_TOKEN no arquivo .env (veja .env.example).")
    db.criar_tabelas()
    app = ApplicationBuilder().token(config.TOKEN).build()
    app.add_handler(TypeHandler(Update, menu.registrar_cliente), group=-1)
    pedidos.registrar(app)      # primeiro: contém a conversa de checkout
    menu.registrar(app)
    catalogo.registrar(app)
    carrinho.registrar(app)
    atendimento.registrar(app)
    admin.registrar(app)
    return app


if __name__ == "__main__":
    print("Bot em execução. Pressione Ctrl+C para parar.")
    criar_app().run_polling()
