"""SETOR 5 - Atendimento: FAQ e contato com atendente (RF10, RF11)."""
from telegram.ext import CallbackQueryHandler

from config import ADMIN_IDS
from setores.utils import botao, btn_menu, esc, responder

FAQ = {
    "troca": ("🔄 Trocas e devoluções", "Você pode trocar ou devolver em até 7 dias após o recebimento, com a peça sem uso e com etiqueta."),
    "prazo": ("🚚 Prazo de entrega", "O prazo é de 3 a 10 dias úteis, dependendo da sua região, após a confirmação do pagamento."),
    "frete": ("📮 Frete", "O frete é calculado pelo CEP. Compras acima de R$ 250,00 têm frete grátis."),
    "pagamento": ("💳 Formas de pagamento", "Aceitamos Pix, cartão de crédito e boleto."),
    "tamanho": ("📏 Guia de tamanhos", "P: 36-38 | M: 40-42 | G: 44-46 | GG: 48-50. Em caso de dúvida, escolha o tamanho maior."),
}


async def ajuda(update, context):
    teclado = [[botao(titulo, f"faq:{k}")] for k, (titulo, _) in FAQ.items()]
    teclado += [[botao("🧑‍💼 Falar com atendente", "atendente")], btn_menu()]
    await responder(update, "💬 <b>Ajuda</b>\nEscolha uma dúvida frequente:", teclado)


async def faq(update, context):
    titulo, resposta = FAQ[update.callback_query.data.split(":")[1]]
    await responder(update, f"<b>{titulo}</b>\n\n{resposta}", [[botao("⬅️ Ajuda", "ajuda")], btn_menu()])


async def atendente(update, context):
    u = update.effective_user
    enviados = 0
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                admin_id,
                f"🔔 {u.full_name} (@{u.username}, id {u.id}) pediu atendimento.\n"
                f"Responda com: /responder {u.id} sua mensagem",
            )
            enviados += 1
        except Exception:
            pass
    if enviados:
        texto = "✅ Avisamos a nossa equipe! Em breve um atendente responde por aqui."
    else:
        texto = "⚠️ Nenhum atendente disponível agora. Consulte as dúvidas frequentes."
    await responder(update, texto, [[botao("⬅️ Ajuda", "ajuda")], btn_menu()])


def registrar(app):
    app.add_handler(CallbackQueryHandler(ajuda, pattern="^ajuda$"))
    app.add_handler(CallbackQueryHandler(faq, pattern="^faq:"))
    app.add_handler(CallbackQueryHandler(atendente, pattern="^atendente$"))
