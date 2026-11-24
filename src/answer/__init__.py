"""Role C (Answers): turn retrieved passages into a cited answer, or refuse.

Modules:
    llm      - one provider-agnostic call to a chat model (OpenAI-compatible HTTP)
    prompts  - the prompt variants CB, V0, V1, V1T, V2 we compare
    parse    - read citations, refusals and stated confidence out of the model's text
    pipeline - answer one question: prompt -> LLM -> parse -> record
"""
