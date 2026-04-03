"""
utils/claude_loop.py — Shared agentic loop extracted from agent.py.
"""

import json
import os
import anthropic

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]


def run_claude_loop(
    system_prompt: str,
    tools: list,
    tool_handler,          # callable(tool_name: str, tool_input: dict) -> str (JSON)
    initial_message: str,
    on_text=None,          # optional callable(text: str) called on each text block
) -> str:
    """
    Run a Claude agentic loop until end_turn.

    Returns the final text response from Claude.
    tool_handler must return a JSON string for each tool call.
    web_search_20250305 is server-side — tool_handler is never called for it.
    """
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    messages = [{"role": "user", "content": initial_message}]
    final_text = ""

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=system_prompt,
            tools=tools,
            messages=messages,
        )

        for block in response.content:
            if hasattr(block, "text") and block.text:
                final_text = block.text
                if on_text:
                    on_text(block.text)

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            # Collect results for client-side tools only
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                # web_search is handled server-side — no client action needed
                if block.name == "web_search":
                    continue
                result_str = tool_handler(block.name, block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_str,
                })

            messages.append({"role": "assistant", "content": response.content})
            if tool_results:
                messages.append({"role": "user", "content": tool_results})
            # If tool_results is empty (all web_search), the assistant message is
            # appended and the loop continues — the API allows this for server-side tools.

    return final_text
