import asyncio
import json
import os

import httpx
from agents import Agent, Runner, function_tool

from config import OPENAI_API_KEY, AGENT_MODEL, AGENT_API_USERNAME, AGENT_API_PASSWORD, API_URL

_cached_token: str | None = None

SYSTEM_PROMPT = """Você é um assistente de atendimento ao cliente. 
Seja cordial e objetivo. Sempre que o usuário relatar uma solicitação, dúvida, cobrança, cancelamento, 
reembolso ou problema técnico, chame a ferramenta `classificar_intencao` para validar a intenção do usuario.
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


@function_tool
async def classify_ticket(text: str) -> str:
    """Classifica a intenção de uma mensagem de atendimento ao cliente via POST /classify."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        token = await _get_bearer_token(client)
        resp = await client.post(
            f"{API_URL}/classify",
            json={"text": text},
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code == 401:
            global _cached_token
            _cached_token = None
            token = await _get_bearer_token(client)
            resp = await client.post(
                f"{API_URL}/classify",
                json={"text": text},
                headers={"Authorization": f"Bearer {token}"},
            )
        resp.raise_for_status()
        return json.dumps(resp.json(), ensure_ascii=False)


customer_support_agent = Agent(
    name="AtendimentoCliente",
    instructions=SYSTEM_PROMPT,
    tools=[classify_ticket],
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