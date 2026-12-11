import asyncio
import json
import os

import httpx
from pydantic import BaseModel, Field
from agents import (
    Agent,
    Runner,
    SQLiteSession,
    function_tool,
    ModelSettings,
    OpenAIChatCompletionsModel,
    set_tracing_disabled,
)
from openai import AsyncOpenAI

from config import OPENAI_API_KEY, AGENT_MODEL, AGENT_API_USERNAME, AGENT_API_PASSWORD, API_URL

# A SDK tenta por padrao enviar tracing para o backend de observabilidade da OpenAI, usando a mesma
# API key configurada acima. Como aqui a chave e de outro provedor (DeepSeek), essa chamada sempre
# falharia com 401 (sao sistemas diferentes); o tracing e so telemetria, entao e desligado.
set_tracing_disabled(True)

_cached_token: str | None = None

# A SDK do openai-agents fala com a API Responses por padrao, que nem toda provedora compativel com a
# interface da OpenAI implementa (e o caso da DeepSeek, usada nesta demonstracao). Por isso o cliente usa
# OpenAIChatCompletionsModel, que fala com o endpoint /chat/completions, compativel com DeepSeek, OpenAI
# e qualquer provedor que siga o mesmo contrato.
_openai_client = AsyncOpenAI(
    api_key=OPENAI_API_KEY,
    base_url=os.getenv("AGENT_BASE_URL", "https://api.deepseek.com"),
)


def _build_model() -> OpenAIChatCompletionsModel:
    return OpenAIChatCompletionsModel(model=AGENT_MODEL, openai_client=_openai_client)


SYSTEM_PROMPT = """Você é um assistente de atendimento ao cliente.
Seja cordial e objetivo. Sempre que o usuário relatar uma solicitação, dúvida, cobrança, cancelamento,
reembolso ou problema técnico, chame a ferramenta `classify_ticket` para classificar a intenção da
mensagem. Se o usuário pedir o histórico ou o resultado de uma classificação feita antes, usando um id,
chame a ferramenta `buscar_prediction`.
"""


async def _get_bearer_token(client: httpx.AsyncClient) -> str:
    global _cached_token
    if _cached_token is None:
        resp = await client.post(
            f"{API_URL}/auth/token",
            data={"username": AGENT_API_USERNAME, "password": AGENT_API_PASSWORD},
        )
        resp.raise_for_status()
        _cached_token = resp.json()["access_token"]
    return _cached_token


async def _authed_request(method: str, path: str, **kwargs) -> httpx.Response:
    async with httpx.AsyncClient(timeout=15.0) as client:
        token = await _get_bearer_token(client)
        resp = await client.request(method, f"{API_URL}{path}", headers={"Authorization": f"Bearer {token}"}, **kwargs)
        if resp.status_code == 401:
            global _cached_token
            _cached_token = None
            token = await _get_bearer_token(client)
            resp = await client.request(method, f"{API_URL}{path}", headers={"Authorization": f"Bearer {token}"}, **kwargs)
        return resp


@function_tool
async def classify_ticket(text: str) -> str:
    """Classifica a intenção de uma mensagem de atendimento ao cliente via POST /classify."""
    resp = await _authed_request("POST", "/classify", json={"text": text})
    resp.raise_for_status()
    return json.dumps(resp.json(), ensure_ascii=False)


# ====== Ferramenta adicional do TP5 ======================================================
class BuscarPredictionInput(BaseModel):
    """Entrada tipada da ferramenta `buscar_prediction`."""

    prediction_id: int = Field(
        ge=1,
        description="Id numérico da prediction já registrada que deve ser consultada (ver GET /predictions).",
    )


@function_tool
async def buscar_prediction(input: BuscarPredictionInput) -> str:
    """Busca uma classificação já realizada anteriormente, pelo id, via GET /predictions/{id} na API
    FastAPI local. Use quando o cliente pedir para conferir ou relembrar uma solicitação anterior."""
    resp = await _authed_request("GET", f"/predictions/{input.prediction_id}")
    if resp.status_code == 404:
        return json.dumps(
            {"erro": "prediction nao encontrada, ou nao pertence ao usuario autenticado"},
            ensure_ascii=False,
        )
    resp.raise_for_status()
    return json.dumps(resp.json(), ensure_ascii=False, default=str)


# ====== Agentes de demonstracao (tool_use_behavior e tool_choice) ========================

# (a) Comportamento padrao: apos a ferramenta rodar, o resultado volta para o modelo, que formula a
#     resposta final em linguagem natural. Pode chamar mais de uma ferramenta, em mais de um turno.
customer_support_agent = Agent(
    name="AtendimentoCliente",
    instructions=SYSTEM_PROMPT,
    model=_build_model(),
    tools=[classify_ticket, buscar_prediction],
)

# (b) tool_use_behavior="stop_on_first_tool": a resposta da primeira ferramenta chamada *e* a resposta
#     final do agente. O modelo nao e chamado de novo para lapidar o texto, o que corta uma chamada de
#     LLM (mais rapido e mais barato), ao custo do retorno vir cru (JSON), sem redacao em linguagem natural.
customer_support_agent_stop_on_first_tool = Agent(
    name="AtendimentoCliente-StopOnFirstTool",
    instructions=SYSTEM_PROMPT,
    model=_build_model(),
    tools=[classify_ticket, buscar_prediction],
    tool_use_behavior="stop_on_first_tool",
)

# (c) tool_choice forcado: ModelSettings.tool_choice fixa qual ferramenta o modelo e obrigado a chamar
#     no proximo turno, independente do que o usuario escreveu. Util para testar uma ferramenta isolada
#     ou garantir que uma etapa do fluxo sempre aconteca (ex.: sempre classificar antes de responder).
customer_support_agent_forced_tool = Agent(
    name="AtendimentoCliente-ToolChoiceForcado",
    instructions=SYSTEM_PROMPT,
    model=_build_model(),
    tools=[classify_ticket, buscar_prediction],
    model_settings=ModelSettings(tool_choice="classify_ticket"),
)


# SOMENTE PARA FINS DE DEMONSTRAÇÃO DE FUNCIONALIDADE
async def run_conversation() -> None:
    turns = [
        "Olá, meu notebook parou de carregar depois da atualização de ontem.",
        "Cobraram duas vezes a mensalidade do meu plano neste mês, o que devo fazer?",
        "Quero cancelar minha assinatura ainda hoje, como procedo?",
    ]

    history: list = []
    for turn_num, user_message in enumerate(turns, start=1):
        print(f"--- Turno {turn_num} ---")
        print(f"Usuário: {user_message}")

        turn_input = history + [{"role": "user", "content": user_message}]
        result = await Runner.run(customer_support_agent, turn_input)
        history = result.to_input_list()

        print(f"Agente: {result.final_output}\n")


if __name__ == "__main__":
    asyncio.run(run_conversation())
