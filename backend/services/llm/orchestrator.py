"""
LLM Orchestrator — the main query pipeline.
Supports streaming SSE responses via Server-Sent Events.

Pipeline:
  1. Classify query mode (hybrid / graph / vector)
  2. Vector search for relevant code chunks
  3. Graph context extraction
  4. Build combined prompt
  5. Stream GPT-4o response
"""
from __future__ import annotations
import json
from typing import AsyncGenerator, Optional

from openai import AsyncOpenAI

from config import settings
from services.graph.graph_store import graph_store
from services.vector.vector_store import search as vector_search
from services.llm.context_builder import build_graph_context, build_code_context
from services.llm.prompts import SYSTEM_PROMPT, QA_TEMPLATE
from services.llm.client_manager import client_manager
from utils.logger import get_logger

logger = get_logger(__name__)


import asyncio

def _generate_local_fallback_response(question: str, vector_results: list, graph_context: str) -> str:
    response = (
        "### ⚠️ LLM Quota Limit Reached / Offline Fallback Mode\n"
        "The configured LLM API is currently at its quota limit or returned an error. Below is a heuristic local synthesis of the retrieved codebase chunks:\n\n"
    )
    if not vector_results:
        response += "No matching code chunks were found in the index for your query.\n"
        return response

    response += "### 🔍 Retrieved Code Entities\n"
    for idx, r in enumerate(vector_results[:3]):
        response += f"#### {idx+1}. Function/Class `{r.name}` in `{r.file}` (Lines {r.line_start}-{r.line_end})\n"
        if r.code:
            code_lines = r.code.splitlines()
            preview = "\n".join(code_lines[:15])
            if len(code_lines) > 15:
                preview += "\n..."
            response += f"```python\n{preview}\n```\n\n"

    # Search for keywords
    keywords = [w.lower() for w in question.lower().split() if len(w) > 3]
    matches = []
    for r in vector_results:
        if r.code:
            for line in r.code.splitlines():
                if any(kw in line.lower() for kw in keywords) and len(line.strip()) > 15:
                    match_str = line.strip()
                    if match_str not in matches:
                        matches.append(match_str)
    if matches:
        response += "### 💡 Matches Related to Your Query\n"
        for m in matches[:6]:
            response += f"- `{m}`\n"
        response += "\n"

    if graph_context:
        response += "### 🕸️ Call and Dependency Relations\n"
        relations = [l.strip() for l in graph_context.splitlines() if "->" in l or "contains" in l.lower() or "calls" in l.lower()]
        if relations:
            for rel in relations[:6]:
                response += f"- {rel}\n"
            response += "\n"

    response += "*(Please configure a valid `GEMINI_API_KEY` (completely free tier available!), `OLLAMA_BASE_URL` (local offline model), or `OPENAI_API_KEY` in `backend/.env` to enable full reasoning capabilities.)*"
    return response





async def stream_query(
    repo_id: str,
    question: str,
    mode: str = "hybrid",
) -> AsyncGenerator[str, None]:
    """
    Stream the LLM answer as Server-Sent Events.
    Each yielded string is a SSE-formatted data line.
    """
    # Step 1: Vector retrieval
    try:
        # Reduce top_k if using local offline model to speed up CPU inference
        top_k = 3 if settings.is_ollama else 8
        vector_results = vector_search(repo_id, question, top_k=top_k) if mode in ("hybrid", "vector") else []
    except Exception as e:
        logger.warning(f"Vector search failed: {e}")
        vector_results = []

    # Step 2: Graph context
    graph = graph_store.load(repo_id)
    graph_context = ""
    if graph and mode in ("hybrid", "graph"):
        # Find seed nodes from vector results (file names)
        seed_files = {r.file for r in vector_results[:3]}
        seed_nodes = [
            nid for nid, data in graph.nodes(data=True)
            if data.get("file", "") in seed_files
        ][:3 if settings.is_ollama else 10]
        graph_context = build_graph_context(graph, question, seed_nodes=seed_nodes or None)

    # Step 3: Build context and prompt
    code_context = build_code_context(vector_results)
    user_prompt = QA_TEMPLATE.format(
        graph_context=graph_context or "Graph data not available.",
        code_context=code_context,
        question=question,
    )

    # Step 4: Emit metadata event
    sources = [
        {
            "file": r.file,
            "name": r.name,
            "line_start": r.line_start,
            "line_end": r.line_end,
            "relevance": r.score,
        }
        for r in vector_results
    ]
    yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

    if settings.is_ollama:
        thinking_msg = "*(Analyzing codebase with local AI... this may take 1-3 minutes on CPU)*\n\n"
        yield f"data: {json.dumps({'type': 'token', 'content': thinking_msg})}\n\n"

    # Step 5: Stream LLM response
    try:
        async def create_stream(client: AsyncOpenAI, chat_model: str):
            stream = await client.chat.completions.create(
                model=chat_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                stream=True,
                temperature=0.2,
                max_tokens=2048,
            )
            async for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content:
                    yield f"data: {json.dumps({'type': 'token', 'content': delta.content})}\n\n"

        async for chunk_data in client_manager.stream_async(create_stream):
            yield chunk_data
    except Exception as e:
        logger.warning(f"OpenAI chat completion failed ({e}). Falling back to local heuristic response.")
        fallback_text = _generate_local_fallback_response(question, vector_results, graph_context)
        # Yield the tokens slowly or chunk by chunk to simulate stream
        words = fallback_text.split(" ")
        for i in range(0, len(words), 3):
            chunk_str = " ".join(words[i:i+3]) + " "
            yield f"data: {json.dumps({'type': 'token', 'content': chunk_str})}\n\n"
            await asyncio.sleep(0.02)

    yield f"data: {json.dumps({'type': 'done'})}\n\n"
