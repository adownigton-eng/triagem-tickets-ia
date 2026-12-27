"""Modo simulado: imita a resposta do Bedrock sem chamar a AWS (custo zero).

Usa regras simples de palavras-chave. Serve para desenvolver e demonstrar a
interface; a qualidade real da triagem só aparece no modo "bedrock".
"""

import re
import time

TEMAS = {
    "pagamento": ["pagamento", "pix", "cartão", "cartao", "pago", "tarjeta", "cobrar"],
    "cobranca_plano": ["plano", "assinatura", "cobrado", "cobrança", "reembolso", "suscripción", "cobro"],
    "impressao": ["imprim", "impressora", "impresora", "ticket"],
    "cardapio": ["cardápio", "cardapio", "produto", "adicional", "menú", "menu", "categoria"],
    "whatsapp": ["whatsapp", "bot", "chatbot"],
    "entrega": ["entrega", "entregador", "delivery", "motoboy", "repartidor"],
    "conta_acesso": ["senha", "login", "acessar", "contraseña", "acceso"],
    "pedidos": ["pedido", "pedir", "pedidos"],
}

PALAVRAS_ES = ["hola", "qué", "cómo", "la ", "los ", "pedidos", "desde", "ayer", "tengo", "necesito", "gracias"]
PALAVRAS_PT = ["oi", "olá", "você", "não", "meu", "minha", "como faço", "obrigad", "está", "ontem"]
PALAVRAS_EN = ["hello", "hi ", "my ", "the ", "please", "can't", "doesn't"]

CRITICA = ["não conseguem pedir", "não recebo pedidos", "parad", "sumiu", "fora do ar", "no pueden pedir", "caído"]
ALTA = ["urgente", "duas vezes", "não imprime", "no imprime", "desde ontem", "desde ayer", "!!"]
NEGATIVO = ["!!", "absurdo", "péssimo", "quero meu dinheiro", "reclamação", "pésimo", "molesto", "sumiu"]
POSITIVO = ["obrigad", "gracias", "parabéns", "adorei", "excelente"]

RESPOSTAS = {
    "pt": {
        "critica": "Entendo a urgência, vamos resolver agora. Pode me enviar o link da sua loja e um print do que aparece para o cliente?",
        "padrao": "Obrigado pelo contato! Vou te ajudar com isso. Pode me enviar mais detalhes ou um print para eu verificar?",
        "duvida": "Claro, te explico! Vou te passar o passo a passo; se travar em alguma etapa, me manda um print.",
    },
    "es": {
        "critica": "Entiendo la urgencia, lo revisamos ahora. ¿Me envías el enlace de tu tienda y una captura de lo que ve el cliente?",
        "padrao": "¡Gracias por escribirnos! Te ayudo con esto. ¿Me puedes enviar más detalles o una captura para revisarlo?",
        "duvida": "¡Claro, te explico! Te paso el paso a paso; si te trabas en algún punto, envíame una captura.",
    },
    "en": {
        "critica": "I understand the urgency, let's fix this now. Could you send your store link and a screenshot of what customers see?",
        "padrao": "Thanks for reaching out! I'll help you with this. Could you share more details or a screenshot?",
        "duvida": "Sure, I'll walk you through it! If you get stuck on any step, send me a screenshot.",
    },
}

PROXIMOS_PASSOS = {
    "critica": "Prioridade máxima: verificar status da loja e do cardápio publicado; se não resolver em 15 min, escalar para N2.",
    "alta": "Reproduzir o problema e coletar prints/IDs de pedido; escalar para N2 se não for configuração.",
    "media": "Pedir os dados que faltam e verificar a configuração relacionada ao tema.",
    "baixa": "Responder com o passo a passo da central de ajuda.",
}


def _contem(texto: str, termos: list[str]) -> int:
    return sum(1 for t in termos if t in texto)


def _idioma(texto: str) -> str:
    pontos = {
        "pt": _contem(texto, PALAVRAS_PT),
        "es": _contem(texto, PALAVRAS_ES) + (2 if re.search(r"[¿¡ñ]", texto) else 0),
        "en": _contem(texto, PALAVRAS_EN),
    }
    melhor = max(pontos, key=pontos.get)
    return melhor if pontos[melhor] > 0 else "pt"


def simular(mensagem: str) -> dict:
    """Devolve um dicionário com os mesmos campos do modelo Triagem."""
    time.sleep(0.8)  # imita a latência de rede
    texto = mensagem.lower()

    pontos_tema = {tema: _contem(texto, termos) for tema, termos in TEMAS.items()}
    tema = max(pontos_tema, key=pontos_tema.get)
    if pontos_tema[tema] == 0:
        tema = "outro"

    if _contem(texto, CRITICA):
        urgencia = "critica"
    elif _contem(texto, ALTA):
        urgencia = "alta"
    elif "como faço" in texto or "cómo" in texto or "how do" in texto:
        urgencia = "baixa"
    else:
        urgencia = "media"

    if _contem(texto, NEGATIVO):
        sentimento = "negativo"
    elif _contem(texto, POSITIVO):
        sentimento = "positivo"
    else:
        sentimento = "neutro"

    idioma = _idioma(texto)
    modelos = RESPOSTAS[idioma]
    chave = "critica" if urgencia == "critica" else "duvida" if urgencia == "baixa" else "padrao"

    resumo = mensagem.strip().split("\n")[0]
    if len(resumo) > 120:
        resumo = resumo[:117] + "..."

    return {
        "tema": tema,
        "urgencia": urgencia,
        "idioma": idioma,
        "sentimento": sentimento,
        "resumo": f"[simulado] {resumo}",
        "rascunho_resposta": modelos[chave],
        "proximo_passo": PROXIMOS_PASSOS[urgencia],
    }


def estimar_tokens(mensagem: str, system_prompt: str) -> dict:
    """Estimativa grosseira (~4 caracteres por token) para mostrar o custo que teria."""
    entrada = (len(mensagem) + len(system_prompt)) // 4 + 150  # + schema do output
    return {"entrada": entrada, "saida": 250}
