import json
import os
from functools import lru_cache
from operator import add
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from chat_tools import TOOLS
from number_check import find_unsupported_numbers
from prompts import ANALYST, MESSAGES, REWRITE, ROUTER, SHOP

MODEL = "gemini-3.1-flash-lite"
BACKUP_MODEL = "gemini-3.5-flash-lite"
TIMEOUT_SECONDS = 10
MAX_FAILURES = 2
MAX_TOOL_ROUNDS = 5
HISTORY_LENGTH = 6

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Route(BaseModel):
    route: Literal["data", "unclear", "greeting", "off_topic"]
    language: Literal["English", "Indonesian"]
    clarifying_question: str | None = None


class ChatState(TypedDict, total=False):
    history: list
    question: str
    route: str
    language: str
    steps: Annotated[list, add]
    results: Annotated[list, add]
    queries: Annotated[list, add]
    failures: int
    rounds: int
    rewrites: int
    unsupported: list
    answer: str


def build_chatbot(router, analyst, tools=TOOLS):
    tools_by_name = {tool.name: tool for tool in tools}

    def sort_question(state):
        messages = [SystemMessage(ROUTER), *state["history"], HumanMessage(state["question"])]
        decision = router.invoke(messages)
        update = {"route": decision.route, "language": decision.language}
        if decision.route == "unclear" and not decision.clarifying_question:
            update["route"] = "data"
        elif decision.route == "unclear":
            update["answer"] = decision.clarifying_question
        elif decision.route != "data":
            update["answer"] = MESSAGES[decision.route][decision.language]
        return update

    def choose_tool(state):
        messages = [
            SystemMessage(ANALYST),
            *state["history"],
            HumanMessage(state["question"]),
            *state.get("steps", []),
        ]
        return {"steps": [analyst.invoke(messages)]}

    def run_tools(state):
        messages, results, queries = [], [], []
        failures = state.get("failures", 0)
        for call in state["steps"][-1].tool_calls:
            try:
                result = tools_by_name[call["name"]].invoke(call["args"])
                results.append({"tool": call["name"], "arguments": call["args"], "result": result})
                if call["name"] == "run_query":
                    queries.append(result["query"])
            except (KeyError, ValueError) as error:
                failures += 1
                result = {"error": str(error)}
            messages.append(ToolMessage(json.dumps(result), tool_call_id=call["id"], name=call["name"]))
        return {
            "steps": messages,
            "results": results,
            "queries": queries,
            "failures": failures,
            "rounds": state.get("rounds", 0) + 1,
        }

    def check_answer(state):
        answer = state["steps"][-1].text.strip()
        earlier = [message.text for message in state["history"]]
        sources = [SHOP, state["question"], earlier, state.get("results", [])]
        unsupported = find_unsupported_numbers(answer, sources)
        update = {"answer": answer, "unsupported": unsupported}
        if unsupported and not state.get("rewrites"):
            update["rewrites"] = 1
            update["steps"] = [HumanMessage(REWRITE.format(numbers=", ".join(unsupported)))]
        return update

    def give_up(state):
        return {"answer": MESSAGES["failed"][state["language"]], "unsupported": []}

    def after_sorting(state):
        return "choose_tool" if state["route"] == "data" else END

    def after_choosing(state):
        return "run_tools" if state["steps"][-1].tool_calls else "check_answer"

    def after_tools(state):
        too_many = state["failures"] > MAX_FAILURES or state["rounds"] > MAX_TOOL_ROUNDS
        return "give_up" if too_many else "choose_tool"

    def after_checking(state):
        if not state["answer"]:
            return "give_up"
        if not state["unsupported"]:
            return END
        return "choose_tool" if isinstance(state["steps"][-1], HumanMessage) else "give_up"

    graph = StateGraph(ChatState)
    for node in (sort_question, choose_tool, run_tools, check_answer, give_up):
        graph.add_node(node.__name__, node)
    graph.add_edge(START, "sort_question")
    graph.add_conditional_edges("sort_question", after_sorting, ["choose_tool", END])
    graph.add_conditional_edges("choose_tool", after_choosing, ["run_tools", "check_answer"])
    graph.add_conditional_edges("run_tools", after_tools, ["choose_tool", "give_up"])
    graph.add_conditional_edges("check_answer", after_checking, ["choose_tool", "give_up", END])
    graph.add_edge("give_up", END)
    return graph.compile()


def has_api_key():
    return bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"))


@lru_cache
def get_chatbot():
    main = ChatGoogleGenerativeAI(model=MODEL, temperature=0, timeout=TIMEOUT_SECONDS, max_retries=1)
    backup = ChatGoogleGenerativeAI(model=BACKUP_MODEL, timeout=TIMEOUT_SECONDS, max_retries=1)
    return build_chatbot(
        main.with_structured_output(Route).with_fallbacks([backup.with_structured_output(Route)]),
        main.bind_tools(TOOLS).with_fallbacks([backup.bind_tools(TOOLS)]),
    )


def ask(question, history=(), chatbot=None):
    messages = [
        HumanMessage(text) if role == "user" else AIMessage(text) for role, text in history[-HISTORY_LENGTH:]
    ]
    state = (chatbot or get_chatbot()).invoke({"question": question, "history": messages})
    return {
        "answer": state["answer"],
        "route": state["route"],
        "tools": [result["tool"] for result in state.get("results", [])],
        "queries": state.get("queries", []),
    }
