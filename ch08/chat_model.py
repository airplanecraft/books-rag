"""Qwen3-4B through Ollama, drafting structured answers.
Book: Chapter 8, section 8.2
Run: python3 ch08/answer_graph.py
"""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from evidence_pack import post

CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3:4b")

# region: chat-model
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

class QwenChat(BaseChatModel):
    """Qwen3-4B through Ollama, behind LangChain's chat interface.
    Thinking is off: the spike measured the same answers far faster
    with think false, and chapter 14 revisits the setting."""
    model: str = CHAT_MODEL

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        roles = {"system": "system", "human": "user", "ai": "assistant"}
        body = {"model": self.model, "stream": False, "think": False,
                "messages": [{"role": roles[m.type], "content": m.content}
                             for m in messages],
                "options": {"temperature": 0, "num_ctx": 2048}}
        text = post("/api/chat", body)["message"]["content"]
        return ChatResult(generations=[
            ChatGeneration(message=AIMessage(content=text))])

    @property
    def _llm_type(self) -> str:
        return "qwen-ollama"
# endregion

# region: generate
SYSTEM = ("You are an insurance policy assistant. Answer only from the "
          "evidence clauses. Reply with one JSON object, no other text: "
          '{"version": "...", "answer": "...", "citations": ['
          '{"product": "...", "version": "...", '
          '"clause_id": "...", "page": 0}], '
          '"refused": false, "next_step": "..."}. '
          "The answer must be a full sentence stating the version. "
          "next_step must be a short sentence. Use only numbers "
          "that appear in the evidence. If the evidence does not answer "
          'the question, set "refused": true, "answer": "not in '
          'evidence", "citations": []. Never invent numbers.')

def draft_answer(state: dict, chat_model) -> dict:
    """One model call: evidence pack in, structured answer out.
    A reply that is not the structured shape is marked, not fixed;
    the check node will refuse it."""
    evidence = "\n\n".join(
        f"[{item['label']}] {item['product']} {item['version']} "
        f"clause {item['clause_id']} page {item['page']}\n{item['text']}"
        for item in state["evidence"])
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content":
                 f"Evidence:\n{evidence}\n\nQuestion: {state['question']}"}]
    reply = chat_model.invoke(messages).content
    cleaned = re.sub(r"^```(?:json)?|```$", "", reply.strip(), flags=re.M)
    try:
        parsed = json.loads(cleaned)
        assert isinstance(parsed.get("citations"), list)
        return parsed
    except (ValueError, AssertionError):
        return {"version": state["version"], "answer": "", "citations": [],
                "refused": False, "unparseable": True}
# endregion
