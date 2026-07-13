"""
LLM prompt templates for all query modes.
"""

SYSTEM_PROMPT = """You are an expert software architect and code analyst.
You are given structured context about a codebase — including call graphs,
dependency relationships, and relevant source code snippets — and you must
answer the user's question accurately and insightfully.

Rules:
- Be precise and technical but clear.
- Reference specific files, functions, and line numbers when relevant.
- If asked about flow/architecture, describe it step by step.
- If the context is insufficient, say so explicitly instead of guessing.
- Format code snippets in markdown code blocks with the language specified.
"""

QA_TEMPLATE = """
## Codebase Context

### Call Graph Subgraph (relevant to query)
{graph_context}

### Related Code Chunks
{code_context}

---

## User Question
{question}

Answer the question thoroughly using the context above.
If generating an execution trace, list steps as a numbered sequence.
"""

DEAD_CODE_TEMPLATE = """
## Potentially Unused Functions Detected
{dead_code_list}

Analyze these functions and suggest which ones are truly dead code vs.
which might be dynamically called, used as callbacks, or entry points.
Provide refactoring suggestions where appropriate.
"""

REFACTOR_TEMPLATE = """
## Code to Analyze for Refactoring
{code_context}

## Call Graph Context
{graph_context}

Identify refactoring opportunities:
1. Functions that are too long
2. Duplicated logic
3. Poor naming
4. Missing error handling
5. Dependency issues

Provide specific, actionable suggestions.
"""

ONBOARDING_TEMPLATE = """
## Repository Structure Overview
{graph_context}

## Key Entry Points and Modules
{code_context}

Generate a comprehensive onboarding guide for a new developer joining this project.
Cover: architecture overview, key modules, entry points, data flow, and how to get started.
"""
