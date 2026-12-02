"""Funções auxiliares usadas por todos os setores."""
import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import BadRequest


def brl(valor):
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def esc(texto):
    return html.escape(str(texto))


def botao(texto, dados):
    return InlineKeyboardButton(texto, callback_data=dados)


def btn_menu():
    return [botao("🏠 Menu principal", "menu")]


async def responder(update, texto, teclado=None):
    """Edita a mensagem (se veio de um botão) ou envia uma nova."""
    markup = InlineKeyboardMarkup(teclado) if teclado else None
    q = update.callback_query
    if q:
        await q.answer()
        try:
            await q.edit_message_text(texto, reply_markup=markup, parse_mode="HTML")
        except BadRequest as e:
            if "not modified" not in str(e).lower():
                await q.message.reply_text(texto, reply_markup=markup, parse_mode="HTML")
    else:
        await update.effective_message.reply_text(texto, reply_markup=markup, parse_mode="HTML")
