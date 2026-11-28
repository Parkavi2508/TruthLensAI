
# TruthLens AI - Project Instructions

## Project
CAT1-100: Claim Fact-Check Against Official Statistics.

## Domain
Indian employment and unemployment statistics.

## Main approach
Adaptive RAG with official PLFS reports.

## Architecture
The project has eight modules:
M1 - Verdict JSON
M2 - Follow-up clarification
M3 - Document processing
M4 - Claim decomposition
M5 - Hybrid retrieval
M6 - Adaptive RAG
M7 - Evaluation
M8 - Reliability and citation validation

## Development rules
1. Implement one module at a time.
2. Do not modify unrelated modules.
3. Use official statistical sources.
4. Never invent statistical figures.
5. Preserve source metadata, table numbers and page numbers.
6. Support unanswerable claims.
7. Validate citations before generating final verdicts.
8. Write tests for every module.
9. Explain code changes before implementing them.
10. Keep the application modular and maintainable.

## Technology
Python, Streamlit, FAISS, BM25,
Sentence Transformers, Gemini API and Pydantic.
