"""A bounded LangGraph workflow for retrieval, generation and source-backed fallback."""
from dataclasses import dataclass
import re
from typing import Callable, TypedDict

from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import Field

from ..agent import ModelError
from ..domain import Design, NAMES, StrictModel, UNITS
from ..physics import objective
from .documents import Attachment, corpus
from .retrieve import CircuitRetriever, DEFAULT_QUERIES, terms


class Question(StrictModel):
    design: Design
    question: str = Field(default="", max_length=360)
    attachment: Attachment | None = None


@dataclass
class Context:
    generate: Callable | None = None
    attachment: Attachment | None = None


class State(TypedDict, total=False):
    design: Design
    parts: dict
    question: str
    query: str
    measurement: str
    docs: list[Document]
    draft: str
    source: str
    answer: str
    route: str


def prepare(state: State):
    design = state["design"]
    value = objective(design, state["parts"])
    unit = UNITS[design.kind]
    return {"query": state["question"].strip() or DEFAULT_QUERIES[design.kind],
            "measurement": f"Computed {value:.5g} {unit} for a target of {design.target:g} {unit}."}


def retrieve(state: State, runtime: Runtime[Context]):
    docs = corpus(state["design"].kind, runtime.context.attachment)
    results = CircuitRetriever(documents=docs).invoke(state["query"])
    return {"docs": results}


def choose(state: State, runtime: Runtime[Context]):
    if not state["docs"]:
        return "abstain"
    return "generate" if runtime.context.generate else "extract"


PROMPT = PromptTemplate.from_template(
    "Circuit: {topology}\nEvidence:\n{excerpts}\nQuestion: {question}\nAnswer in one sentence."
)


def generate(state: State, runtime: Runtime[Context]):
    excerpts = "\n".join(f"[{i}] {doc.page_content}" for i, doc in enumerate(state["docs"], 1))
    chain = PROMPT | RunnableLambda(lambda p: runtime.context.generate("explain", p.to_string()))
    try:
        draft = chain.invoke({"topology": NAMES[state["design"].kind],
                              "question": state["question"].strip() or "Explain this circuit.",
                              "excerpts": excerpts})
    except ModelError:
        return {"source": "Reference notes · model unavailable", "draft": ""}
    return {"draft": draft.strip()}


def verify(state: State):
    draft = state["draft"]
    markers = re.findall(r"\[(\d+)\]", draft)
    plain = re.sub(r"\[\d+\]|\b[RLC][12]\b", "", draft)
    if not draft:
        return {"route": "extract"}
    if len(re.findall(r"[a-zA-Z]{2,}", plain)) < 2:
        return {"route": "extract", "source": "Reference notes · incomplete model answer"}
    if re.search(r"\d", plain):
        return {"route": "extract", "source": "Reference notes · model added unverified numbers"}
    sources = {str(i): set(terms(doc.page_content)) for i, doc in enumerate(state["docs"], 1)}
    words = set(terms(plain))
    if markers:
        if any(m not in sources or not words.intersection(sources[m]) for m in markers):
            return {"route": "extract", "source": "Reference notes · invalid citation"}
    elif state["question"].strip():
        # Some local models omit IDs. Link only a close paraphrase of the top passage.
        if len(words) < 3 or len(words & sources["1"]) / len(words) < 0.8:
            return {"route": "extract", "source": "Reference notes · insufficient source match"}
        return {"route": "answer", "source": "AI draft · source matched by text",
                "answer": draft + " [1]"}
    return {"route": "answer", "source": "AI draft", "answer": draft}


def extract(state: State):
    return {"source": state.get("source", "Reference notes"), "route": "extract",
            "answer": state["docs"][0].page_content + " [1]"}


def abstain(state: State):
    return {"source": "No matching reference", "route": "abstain",
            "answer": "I could not find a relevant passage. Rephrase the question or attach a reference."}


def compile_graph():
    flow = StateGraph(State, context_schema=Context)
    for node in (prepare, retrieve, generate, verify, extract, abstain):
        flow.add_node(node.__name__, node)
    flow.add_edge(START, "prepare")
    flow.add_edge("prepare", "retrieve")
    flow.add_conditional_edges("retrieve", choose, ["abstain", "extract", "generate"])
    flow.add_edge("generate", "verify")
    flow.add_conditional_edges("verify", lambda s: s["route"], {"extract": "extract", "answer": END})
    flow.add_edge("abstain", END)
    flow.add_edge("extract", END)
    return flow.compile()


GRAPH = compile_graph()


def answer(design, parts, generate_fn=None, question="", attachment=None):
    state = GRAPH.invoke({"design": design, "parts": parts, "question": question},
                         context=Context(generate_fn, attachment))
    citations = [{"id": i, **doc.metadata, "excerpt": doc.page_content}
                 for i, doc in enumerate(state["docs"], 1)]
    return {"text": state["measurement"] + " " + state["answer"],
            "source": state["source"], "route": state["route"], "citations": citations}
