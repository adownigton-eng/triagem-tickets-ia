"""Triagem de tickets de suporte com Claude no Amazon Bedrock.

Recebe a mensagem de um cliente e devolve um objeto estruturado com
tema, urgência, idioma, sentimento, resumo e um rascunho de resposta.
"""

import os
from typing import Literal

from anthropic import AnthropicBedrockMantle
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
MODELO = os.getenv("BEDROCK_MODEL", "anthropic.claude-opus-5-5")
# "simulado" não chama a AWS (custo zero); "bedrock" usa o modelo de verdade.
MODO = os.getenv("MODO", "simulado")

# Preço por 1M de tokens (US$, tabela da API Anthropic) só para estimar custo.
# O Bedrock tem tabela própria: https://aws.amazon.com/bedrock/pricing/
PRECOS = {
    "anthropic.claude-opus-5-5": (4.00, 20.00),
    "anthropic.claude-sonnet-5-5": (2.00, 10.00),
    "anthropic.claude-haiku-5-5": (0.10, 0.50),
}

SYSTEM_PROMPT = """Você faz a triagem de tickets de suporte de uma plataforma \
de pedidos online para restaurantes (cardápio digital, delivery, pagamentos, \
impressão de pedidos, chatbot de WhatsApp).

Para cada mensagem de cliente:
- Classifique o tema e a urgência. "critica" é só quando a loja está parada \
(não recebe pedidos, não consegue cobrar). Dúvida de uso é "baixa".
- Identifique o idioma da mensagem e escreva o rascunho de resposta nesse idioma.
- O rascunho deve ser curto (2 a 4 frases), cordial e prático. Não invente \
prazos, políticas ou causas que a mensagem não permite afirmar; se faltar \
informação, peça o dado que falta.
- Em "proximo_passo", diga ao atendente o que fazer internamente (ex.: \
escalar para N2, pedir print, verificar configuração X)."""


class Triagem(BaseModel):
    tema: Literal[
        "pagamento",
        "pedidos",
        "cardapio",
        "entrega",
        "impressao",
        "whatsapp",
        "conta_acesso",
        "cobranca_plano",
        "outro",
    ]
    urgencia: Literal["baixa", "media", "alta", "critica"]
    idioma: Literal["pt", "es", "en", "outro"]
    sentimento: Literal["positivo", "neutro", "negativo"]
    resumo: str = Field(description="Uma frase com o problema do cliente.")
    rascunho_resposta: str
    proximo_passo: str


class TriagemRecusada(Exception):
    """O modelo recusou a mensagem (stop_reason == "refusal")."""


def criar_cliente() -> AnthropicBedrockMantle:
    # As credenciais vêm da cadeia padrão da AWS (aws configure / variáveis de ambiente).
    return AnthropicBedrockMantle(aws_region=AWS_REGION)


def estimar_custo(uso: dict) -> float | None:
    """Custo em US$ de uma chamada, ou None se o modelo não está na tabela."""
    if MODELO not in PRECOS:
        return None
    preco_entrada, preco_saida = PRECOS[MODELO]
    return (uso["entrada"] * preco_entrada + uso["saida"] * preco_saida) / 1_000_000


def triar(mensagem: str, cliente: AnthropicBedrockMantle | None = None) -> tuple[Triagem, dict]:
    """Classifica uma mensagem. Retorna a triagem e o uso de tokens."""
    if MODO == "simulado":
        from simulador import estimar_tokens, simular

        return Triagem(**simular(mensagem)), estimar_tokens(mensagem, SYSTEM_PROMPT)

    cliente = cliente or criar_cliente()
    resposta = cliente.messages.parse(
        model=MODELO,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": mensagem}],
        output_config={"effort": "low"},
        output_format=Triagem,
    )

    if resposta.stop_reason == "refusal":
        raise TriagemRecusada("O modelo recusou esta mensagem.")

    uso = {
        "entrada": resposta.usage.input_tokens,
        "saida": resposta.usage.output_tokens,
    }
    return resposta.parsed_output, uso


if __name__ == "__main__":
    exemplo = "Boa noite, meu cardápio sumiu do link e os clientes não conseguem pedir, é sexta à noite!!"
    triagem, uso = triar(exemplo)
    print(triagem.model_dump_json(indent=2))
    print(f"Modo: {MODO} | Tokens: {uso} | Custo (estimado): US$ {estimar_custo(uso) or 0:.5f}")
