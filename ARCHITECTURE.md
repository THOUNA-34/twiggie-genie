# Architecture

```mermaid
flowchart LR
  B[Browser chat] -->|SSE| G[Genie agent]
  G <--> L[LLM on Groq]
  G -->|MCP| M[MCP server /mcp]
  X[Claude Desktop, Inspector] -->|MCP| M
  R[REST API] --> C
  M --> C[catalog + orders + guardrails]
  C --> D[(Postgres on Neon)]
```

One FastAPI service hosts the REST API, the MCP server and Genie.

## Guardrails live in code
REST and MCP call the same `catalog` and `orders` functions, so no client can skip the checks.
- Allergen and diet are checked at search, menu, add, preview and place. Unknown allergen data is blocked
  for users with allergies.
- Restaurant descriptions are never sent to the model, which removes that prompt injection route.
- Orders above ₹2,000 need an explicit `confirm_high_value`.

## Why the confirmation id is in code
A prompt can be ignored or manipulated. The id is stored server-side, tied to one user and one exact cart,
expires in 5 minutes and works once. It proves a preview happened, not that a human agreed: an external
MCP client is trusted to ask its user.

## Ask or act (Genie)
Genie acts when the message names a food, meal, diet or price. It asks one question only when there is no
food clue or the message refers to an empty cart. The model never receives `place_order`; code places the
order after the user types "yes".

## Order lifecycle
Status is computed from time since placing: PLACED, ACCEPTED (20 s), PREPARING (40 s),
OUT_FOR_DELIVERY (80 s), DELIVERED (120 s). Cancel is allowed only in the first two.
