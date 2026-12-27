# Triagem de tickets com Amazon Bedrock

![testes](https://github.com/adownigton-eng/triagem-tickets-ia/actions/workflows/testes.yml/badge.svg)

**Problema:** no suporte, boa parte do tempo vai em ler, classificar e descobrir o que falta perguntar.
**Ideia:** a IA organiza o chamado e rascunha a resposta. **Quem decide e envia é a pessoa.**

Projeto de estudo, com mensagens fictícias e código feito com apoio de IA. Uma mensagem de cliente entra e sai uma triagem estruturada
(tema, urgência, idioma, sentimento, resumo, rascunho de resposta e próximo passo),
gerada pelo Claude rodando no **Amazon Bedrock**.

```
Mensagem do cliente ──► Streamlit (app.py) ──► triagem.py ──► Amazon Bedrock (Claude)
                                                   │
                         Pydantic valida o JSON ◄──┘  (structured outputs)
```

## O que o projeto mostra

- Chamada ao Claude no Bedrock com o SDK oficial da Anthropic (`AnthropicBedrockMantle`)
- **Structured outputs**: a resposta segue um schema Pydantic, sem precisar fazer parsing de texto
- Autenticação pela cadeia padrão da AWS (IAM), sem chave fixa no código
- Controle de custo com `effort: "low"` e modelo configurável por variável de ambiente
- Tratamento de recusa (`stop_reason == "refusal"`) e de erros de credencial ou acesso

## Modos de execução

| `MODO` no `.env` | O que faz | Custo |
|---|---|---|
| `simulado` (padrão) | `simulador.py` gera a triagem por regras locais e estima quanto a chamada custaria no Bedrock | zero, não precisa de conta AWS |
| `bedrock` | chama o Claude de verdade no Amazon Bedrock | ~US$ 0,01 por ticket |

O restante do código é igual nos dois modos: o simulado devolve o mesmo modelo
Pydantic `Triagem`, então trocar de um para o outro é só mudar a variável.

## Configurar a AWS (só para o modo `bedrock`)

1. **Criar a conta** em <https://aws.amazon.com> com e-mail pessoal. Pede cartão de crédito.
2. **Proteger a conta root**: ative o MFA (IAM → Security credentials).
3. **Alerta de gasto**: Billing → Budgets → *Create budget* → modelo "Zero spend" ou
   um mensal de US$ 5 com aviso por e-mail.
4. **Usuário para a CLI**: IAM → Users → *Create user* `bedrock-estudos` → anexar a
   política `AmazonBedrockFullAccess` → aba *Security credentials* → *Create access key*
   (tipo "CLI"). Guarde a chave; ela só aparece uma vez.
5. **Liberar os modelos Anthropic**: console do Bedrock, região **us-east-1** → *Model
   catalog* → abra o Claude → preencha o formulário de caso de uso na primeira vez.
6. **Instalar e configurar a CLI** (no PowerShell):
   ```powershell
   winget install Amazon.AWSCLI
   aws configure   # chave, segredo, região us-east-1, formato json
   ```

## Rodar

```powershell
git clone https://github.com/adownigton-eng/triagem-tickets-ia
cd triagem-tickets-ia
.\.venv\Scripts\Activate.ps1      # se ainda não existir: python -m venv .venv
pip install -r requirements.txt
copy .env.example .env            # já vem com MODO=simulado

python triagem.py                 # teste rápido no terminal
streamlit run app.py              # interface web em http://localhost:8501
```

## Testes

```powershell
python -m unittest discover -s tests
```

Rodam sem conta AWS. Eles conferem o modo simulado e o tratamento das respostas, não a qualidade do modelo real.

## Custo

Cada triagem usa cerca de 600 tokens de entrada e 300 de saída. Com o Claude Opus 5.5
fica na faixa de **US$ 0,01 por ticket**. O Bedrock tem tabela própria; confira em
<https://aws.amazon.com/bedrock/pricing/>. Para gastar bem menos, troque o modelo no
`.env` para `anthropic.claude-haiku-5-5`.

## Próximos passos (ideias)

- Processar um CSV de tickets em lote e gerar um relatório por tema/urgência
- Comparar Opus x Haiku em um conjunto de 20 tickets rotulados à mão (mini-eval)
- Publicar como API com AWS Lambda + API Gateway
