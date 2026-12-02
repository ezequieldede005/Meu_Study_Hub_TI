"""SETOR 6 - Administração (RF12 a RF15, RN05). Só IDs em ADMIN_IDS."""
from functools import wraps

from telegram.ext import CommandHandler

import database as db
from config import ADMIN_IDS
from setores.pedidos import ICONE
from setores.utils import brl, esc


def somente_admin(func):
    @wraps(func)
    async def wrapper(update, context):
        if update.effective_user.id not in ADMIN_IDS:  # RF15 / RN05
            await update.message.reply_text("⛔ Comando restrito ao administrador.")
            return
        return await func(update, context)
    return wrapper


@somente_admin
async def painel(update, context):
    status = "\n".join(f"  {n} = {s}" for n, s in enumerate(db.STATUS, 1))
    await update.message.reply_text(
        "🛠 Painel do administrador\n\n"
        "/listar - lista produtos\n"
        "/novoproduto Nome | Categoria | Preço | Tamanhos | Estoque\n"
        "/estoque <id> <quantidade>\n"
        "/removerproduto <id>\n"
        "/pedidos_admin - últimos pedidos\n"
        "/status <id_pedido> <número>\n" + status + "\n"
        "/responder <id_cliente> <mensagem>"
    )


@somente_admin
async def listar(update, context):
    prods = db.listar_todos_produtos()
    linhas = [f"#{p['id']} {p['nome']} [{p['categoria']}] {brl(p['preco'])} - estoque {p['estoque']}" for p in prods]
    await update.message.reply_text("\n".join(linhas) or "Nenhum produto cadastrado.")


@somente_admin
async def novoproduto(update, context):
    partes = [p.strip() for p in update.message.text.partition(" ")[2].split("|")]
    if len(partes) != 5:
        await update.message.reply_text("Uso: /novoproduto Nome | Categoria | Preço | Tamanhos | Estoque\nEx.: /novoproduto Camisa Polo | Camisetas | 89,90 | P,M,G | 10")
        return
    nome, cat, preco, tams, estoque = partes
    try:
        preco, estoque = float(preco.replace(",", ".")), int(estoque)
        if preco < 0 or estoque < 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ Preço e estoque devem ser números positivos.")
        return
    id_prod = db.criar_produto(nome, cat, preco, tams, estoque)
    await update.message.reply_text(f"✅ Produto #{id_prod} cadastrado.")


@somente_admin
async def estoque(update, context):
    try:
        id_prod, qtd = int(context.args[0]), int(context.args[1])
        if qtd < 0:
            raise ValueError
    except (IndexError, ValueError):
        await update.message.reply_text("Uso: /estoque <id> <quantidade>")
        return
    ok = db.atualizar_estoque(id_prod, qtd)
    await update.message.reply_text("✅ Estoque atualizado." if ok else "⚠️ Produto não encontrado.")


@somente_admin
async def removerproduto(update, context):
    try:
        ok = db.remover_produto(int(context.args[0]))
    except (IndexError, ValueError):
        await update.message.reply_text("Uso: /removerproduto <id>")
        return
    await update.message.reply_text("✅ Produto removido do catálogo." if ok else "⚠️ Produto não encontrado.")


@somente_admin
async def pedidos_admin(update, context):
    peds = db.listar_pedidos_admin()
    linhas = [f"#{p['id']} {p['cliente']} - {ICONE[p['status']]} {p['status']} - {brl(p['total'])}" for p in peds]
    await update.message.reply_text("\n".join(linhas) or "Nenhum pedido ainda.")


@somente_admin
async def status(update, context):
    try:
        id_ped, n = int(context.args[0]), int(context.args[1])
        if n < 1:
            raise IndexError
        novo = db.STATUS[n - 1]
    except (IndexError, ValueError):
        await update.message.reply_text("Uso: /status <id_pedido> <número>. Veja os números em /admin")
        return
    id_cliente = db.atualizar_status(id_ped, novo)
    if id_cliente is None:
        await update.message.reply_text("⚠️ Pedido não encontrado.")
        return
    await update.message.reply_text(f"✅ Pedido #{id_ped} agora está: {novo}")
    try:
        await context.bot.send_message(id_cliente, f"{ICONE[novo]} Seu pedido #{id_ped} mudou para: {novo}")
    except Exception:
        pass


@somente_admin
async def responder_cliente(update, context):
    try:
        id_cliente = int(context.args[0])
        msg = " ".join(context.args[1:]).strip()
        if not msg:
            raise ValueError
    except (IndexError, ValueError):
        await update.message.reply_text("Uso: /responder <id_cliente> <mensagem>")
        return
    try:
        await context.bot.send_message(id_cliente, f"🧑‍💼 Atendente: {msg}")
        await update.message.reply_text("✅ Mensagem enviada.")
    except Exception:
        await update.message.reply_text("⚠️ Não consegui enviar (o cliente precisa ter iniciado o bot).")


def registrar(app):
    app.add_handler(CommandHandler("admin", painel))
    app.add_handler(CommandHandler("listar", listar))
    app.add_handler(CommandHandler("novoproduto", novoproduto))
    app.add_handler(CommandHandler("estoque", estoque))
    app.add_handler(CommandHandler("removerproduto", removerproduto))
    app.add_handler(CommandHandler("pedidos_admin", pedidos_admin))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("responder", responder_cliente))
