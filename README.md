# Twiggy Genie

Food ordering through a commerce API, a remote MCP server and a web agent (Genie) that uses the same tools.

- **Live app:** https://YOUR-APP.onrender.com
- **MCP endpoint:** `https://YOUR-APP.onrender.com/mcp` (Streamable HTTP, bearer token per user)
- **API docs:** `/docs`

## Get a test token

```bash
curl -X POST https://YOUR-APP.onrender.com/api/eval/token -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Send it as `Authorization: Bearer <token>`. The free server sleeps when idle, so the first call can be slow.

## MCP tools

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.seed
LLM_API_KEY=your-groq-key python -m uvicorn app.main:app --reload
python -m pytest
```

Settings: `DATABASE_URL` (default SQLite), `JWT_SECRET`, `LLM_API_KEY`, `LLM_MODEL`.

## Evals

`python evals/run_evals.py --limit 25 --fresh` (with the app running).

| Metric | First run | After fixes |
|---|---|---|
| Task success | 14/25 | TODO |
| Constraint violations | 0 | TODO |
| Avg tool calls | 1.5 | TODO |
| Avg latency | 2.0 s | TODO |
| Cost at list price | $0.0259 | TODO |

"Refuse or alternative" intents are checked loosely: nothing unsafe in the cart and a reply.

**One failure and the fix:** Genie asked users which city they were in, because the model was never given
the profile. The profile is now part of the system prompt.

## Bonus: Hinglish

Try "300 ke andar kuch spicy veg khana mangao", then "haan" after the preview.

## Known limits

- Allergies mentioned only in chat are not enforced in code; profile allergies are.
- Delivery ETA assumes the user is at the centre of their city's restaurants, travelling at 20 km/h.
- Genie's chat memory is in server memory and resets on restart.
- Restaurants take orders only when flagged open and within opening hours (IST).
