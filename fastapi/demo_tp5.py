"""Demonstrações do TP5: ferramenta adicional, tool_use_behavior, tool_choice e SQLiteSession.

Uso:
    python demo_tp5.py sessao      -> roda uma mensagem na sessão persistente (pode ser chamado
                                       várias vezes, em processos separados, para provar que o
                                       histórico sobrevive a um reinício do programa)
    python demo_tp5.py comportamento -> compara, lado a lado, o agente padrão, o agente com
                                       tool_use_behavior="stop_on_first_tool" e o agente com
                                       tool_choice forçado para "classify_ticket"
"""

import asyncio
import sys

from agents import Runner, SQLiteSession

from agent import (
    customer_support_agent,
    customer_support_agent_stop_on_first_tool,
    customer_support_agent_forced_tool,
)

SESSION_DB_PATH = "agent_memory.db"
SESSION_ID = "cliente-demo-tp5"


async def demo_sessao_persistente(mensagem: str) -> None:
    """Cada chamada deste processo cria um SQLiteSession NOVO apontando para o MESMO arquivo em disco.
    O objeto Python não é reaproveitado entre chamadas: isso é o que prova que a memória persiste no
    arquivo (agent_memory.db), e não apenas na memória do processo."""
    session = SQLiteSession(SESSION_ID, SESSION_DB_PATH)

    historico_antes = await session.get_items()
    print(f"Itens no histórico ANTES deste turno: {len(historico_antes)}")

    result = await Runner.run(customer_support_agent, mensagem, session=session)

    historico_depois = await session.get_items()
    print(f"Itens no histórico DEPOIS deste turno: {len(historico_depois)}")
    print(f"Usuário: {mensagem}")
    print(f"Agente:  {result.final_output}")


def _tool_calls(result) -> list[str]:
    """Extrai, de result.new_items, os nomes das ferramentas chamadas nesse turno (para evidenciar
    no log se a ferramenta foi ou nao acionada)."""
    nomes = []
    for item in result.new_items:
        tipo = getattr(item, "type", "")
        if tipo == "tool_call_item":
            raw = getattr(item, "raw_item", None)
            nomes.append(getattr(raw, "name", str(raw)))
    return nomes


async def demo_comportamento() -> None:
    mensagem = "Fui cobrado duas vezes no cartão esse mês, quero entender o motivo."

    print("=" * 80)
    print("1) Agente PADRÃO (tool_use_behavior='run_llm_again', o default)")
    print("   -> a ferramenta roda, o resultado volta pro modelo, e o modelo redige a resposta final.")
    r1 = await Runner.run(customer_support_agent, mensagem)
    print(f"Ferramentas chamadas: {_tool_calls(r1)}")
    print(f"Resposta final: {r1.final_output}")
    print(f"Quantidade de itens gerados no turno: {len(r1.new_items)}")

    print("=" * 80)
    print("2) Agente com tool_use_behavior='stop_on_first_tool'")
    print("   -> a resposta da PRIMEIRA ferramenta chamada já é a resposta final do agente.")
    print("      O modelo não é chamado de novo para formatar texto: sai o JSON cru da ferramenta.")
    r2 = await Runner.run(customer_support_agent_stop_on_first_tool, mensagem)
    print(f"Ferramentas chamadas: {_tool_calls(r2)}")
    print(f"Resposta final: {r2.final_output}")
    print(f"Quantidade de itens gerados no turno: {len(r2.new_items)}")

    print("=" * 80)
    print("3) Agente com tool_choice FORÇADO para 'classify_ticket'")
    print("   -> mesmo com uma mensagem que não pede nada (ex.: 'oi, bom dia'), o agente é obrigado")
    print("      a chamar classify_ticket nesse turno, porque o tool_choice fixa a ferramenta.")
    mensagem_neutra = "Oi, bom dia!"
    r3 = await Runner.run(customer_support_agent_forced_tool, mensagem_neutra)
    print(f"Mensagem do usuário: {mensagem_neutra}")
    print(f"Ferramentas chamadas: {_tool_calls(r3)}")
    print(f"Resposta final: {r3.final_output}")


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "comportamento"

    if modo == "sessao":
        mensagem = " ".join(sys.argv[2:]) or "Olá, meu pedido não chegou ainda."
        asyncio.run(demo_sessao_persistente(mensagem))
    else:
        asyncio.run(demo_comportamento())
