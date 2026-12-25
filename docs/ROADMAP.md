# Suggested 4-week development roadmap

| Week | Milestone | Evidence |
|---|---|---|
| 1 | Local demo, Compose/PostgreSQL, understand graph and MCP; add new policy documents | Your own test results and screen recording |
| 2 | Add chunking, embeddings (sentence-transformers), pgvector and BM25 fusion | Compare BM25 and hybrid Hit@k/MRR on 50+ held-out labeled queries |
| 3 | Enable local LLM, verify citations, handle injection and unsupported answers, add error traces | A faithfulness/error analysis with latency and cost measurements |
| 4 | Add auth and per-user access, CI integration, deployment and improved UX | Private demo or synthetic-only public deployment; technical case study |

Keep changes small and measurable. Do not label planned items as completed. Focus on understanding and explaining tradeoffs; salary and remote hiring are competitive, and a portfolio is only one factor.
