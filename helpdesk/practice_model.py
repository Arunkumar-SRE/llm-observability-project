"""A stand-in for a real AI model, so the project runs free and without a key.

It follows two simple rules:
1. A new customer message  -> ask for a tool.
2. A tool result came back -> write the reply from that result.
A real model decides these things by itself. The traces look the same.
"""
import json
import uuid

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class PracticeModel(BaseChatModel):
    @property
    def _llm_type(self):
        return "practice-model"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        last = messages[-1]
        if isinstance(last, HumanMessage):
            reply = self._choose_tool(last.text)
        elif isinstance(last, ToolMessage):
            reply = self._write_reply(last)
        else:
            reply = AIMessage("How can I help you?")

        # Rough count: about 4 letters per token.
        used = sum(len(m.text) for m in messages) // 4
        written = max(1, len(reply.text) // 4)
        reply.usage_metadata = {"input_tokens": used, "output_tokens": written, "total_tokens": used + written}
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _choose_tool(self, question):
        wants_person = any(w in question.lower() for w in ("person", "human", "ticket", "complain"))
        name = "create_ticket" if wants_person else "search_policy"
        args = {"problem": question} if wants_person else {"question": question}
        return AIMessage("", tool_calls=[{"name": name, "args": args, "id": uuid.uuid4().hex}])

    def _write_reply(self, message):
        result = json.loads(message.text)
        if "ticket" in result:
            return AIMessage(f"I have created ticket {result['ticket']}. A person will contact you.")
        if not result.get("text"):
            return AIMessage("Sorry, I could not find this in our policies. Would you like to talk to a person?")
        return AIMessage(result["text"])
