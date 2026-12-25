# Technical interview preparation

Use these questions to understand the starter rather than memorize unsupported claims.

1. **What problem does AgentWork AI solve?** Routes business questions to specialist workflows that retrieve policies, aggregate sample sales or prepare reviewable drafts.
2. **Why LangGraph instead of a plain function?** Typed shared state, explicit nodes and conditional edges make orchestration inspectable and allow later extension. A simple router is enough for this scope.
3. **Is this autonomous multi-agent collaboration?** No. It is deterministic supervisor routing to one specialist per request. Collaborative planning and feedback loops are future work.
4. **What is MCP?** A protocol for exposing tools and resources to clients. Here a real stdio server describes two typed tools and the client initializes a session and calls them.
5. **How do you prove MCP is implemented?** Run test_mcp; it invokes the subprocess server via the SDK and validates both real tool paths.
6. **Why use BM25?** It works cheaply on CPU, has explainable keyword relevance and needs no embedding API. It misses semantic paraphrases and needs benchmarking.
7. **Is this vector RAG?** No. Sparse lexical retrieval returns source passages; optionally a local LLM generates from them. Dense embeddings and hybrid search are planned.
8. **How does the no-key mode work?** It returns source evidence directly, so there is no LLM generation or model token cost. It is an extractive baseline.
9. **What if the model is unavailable?** The Ollama adapter uses a bounded HTTP timeout and falls back to extractive evidence with a warning. It does not silently pretend to have generated a response.
10. **What is a hallucination and how is it handled?** Unsupported generation. A prompt restricts the model to evidence, but does not guarantee factuality; output verification and broader evaluations are planned.
11. **How is SQL injection constrained?** No free-form SQL is generated. Only three fixed grouping columns are mapped from an allow-list; data and run IDs are bound parameters.
12. **Why support both SQLite and PostgreSQL?** SQLite is convenient for local demos, PostgreSQL supports a more realistic shared deployment. The adapter uses differing parameter placeholders.
13. **How do approvals work?** A compare-and-set SQL update transitions only awaiting_approval rows. Repeat decisions return HTTP 409. No email or external mutation exists.
14. **How would you implement actual sending safely?** Authenticated owner approval, scoped tool permissions, transactional outbox, idempotency, audit log and explicit user consent before connector invocation.
15. **Are workflow checkpoints durable?** No. Completed run payloads are stored; in-flight workflow state is not checkpointed. LangGraph persistence would add resumability.
16. **What tests exist?** API scenarios, routing, retrieval and abstention, aggregation, approval replay, invalid input, key authentication, real MCP subprocess and an optional PostgreSQL test.
17. **What is hit@k?** Proportion of retrieval queries where the expected source appears among the first k results. The packaged test has seven labeled retrieval cases.
18. **What does 10/10 evaluation mean?** All ten tiny hand-authored examples passed assertions in the extractive/direct/SQLite mode. It is not evidence of generalization or model accuracy.
19. **How would you improve evaluation?** Use blind real-world paraphrases, irrelevant/ambiguous queries, prompt injection, labeled evidence relevance, answer faithfulness, confidence, latency p95 and cost.
20. **What production gaps remain?** Auth/tenancy, migrations, connection pool, rate limiting, observability, robust queues, model/citation verification, load and security testing.
21. **Why FastAPI?** Pydantic schemas, generated OpenAPI, asynchronous endpoints and convenient integration testing.
22. **How would you scale?** Separate workers, external MCP services, pooled Postgres, vector index, caching, queues, trace instrumentation and concurrency controls.
23. **How would you deploy?** Build a Docker container, provide external Postgres and secrets, enforce HTTPS and auth, run tests and health checks. The local Compose definition is included, but must be tested on your machine.
24. **How do your NLP skills apply?** Tokenization, term weighting, retrieval relevance, abstention, evaluation and future semantic retrieval improvements.
25. **What did you personally contribute?** Answer honestly after reviewing, modifying and running the starter. Discuss the feature you implemented, the bug you debugged, your measured results and limitations rather than claiming unverified work.

## 90-second demo order
1. Explain the problem and architecture (15 seconds).
2. Ask refund policy; show the exact source and trace (20 seconds).
3. Analyse revenue by region; explain safe SQL and chart (20 seconds).
4. Draft and approve; explain no sending and replay prevention (20 seconds).
5. Show tests, limitations and next milestone (15 seconds).
