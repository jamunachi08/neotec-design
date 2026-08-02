# Neotec on Frappe — design pack

This is a concrete design for rebranding Frappe's `shop` app as **Neotec**,
plus wiring the "AI trip planner" idea from `tripmate_ai_LLM` into Shop's
existing agent framework instead of the dead-end LoRA fine-tune.

It's a patch set, not a full app — apply it on top of a cloned
`github.com/frappe/shop` checkout. Files here mirror the paths inside that
repo (e.g. this pack's `hooks.py` → `apps/shop/shop/hooks.py`).

## Contents

| File | Replaces / adds |
|---|---|
| `rename_to_neotec.sh` | Automates the shop → neotec rename across the repo |
| `hooks.py` | Rebranded app manifest |
| `agent/setup.py` | Renamed agent + instructions covering the new tool |
| `agent/travel_tools.py` | New Flow tool: AI itinerary/trip planning |
| `frontend/index.html`, `frontend/package.json` | Rebranded admin shell |

## Why this shape

1. **Renaming is mechanical, not architectural.** Shop's storefront, admin,
   and data model don't care what the app is called — only `hooks.py`,
   the frontend shell, and the Builder theme assets carry the "Shop" name.
   So the rename script + 4 small file edits below cover ~90% of the visible
   surface. The doctype `module` field rename (step 4 in the script) is the
   only structurally risky part — do it on a fresh site, not a live one.

2. **The AI planner belongs inside Shop's `flow`-based agent, not as a
   separate Gradio app.** `tripmate`'s `huggingface_space/app.py` never
   actually called its fine-tuned model — it returned a hardcoded stub. And
   the fine-tune itself (627 examples generated from one template prompt
   across 10 cities × 3 budgets × 5 interests) is too narrow to reliably beat
   a well-prompted general model. Rather than maintaining a GPU fine-tuning
   pipeline, a separate Space, and a separate auth boundary, `travel_tools.py`
   below adds the same JSON-itinerary capability as **one more tool** on the
   agent Shop already ships (`shop/agent/tools.py`, registered through
   `shop/agent/setup.py::sync()`), so it shares the merchant's login, the
   confirmation-before-mutating-anything pattern, and the transcript UI you
   already have in `Assistant.vue` / `AgentComposer.vue`.

3. **No new doctype required to start.** The tool below is read-only — it
   proposes an itinerary and returns it in the chat transcript. If Neotec's
   product direction is "sell travel packages," the natural next step is a
   `Neotec Trip` doctype (mirroring how Shop treats `Item`/`Item Price` as
   the source of truth) so a proposed itinerary can be saved and priced —
   flagged as a follow-up rather than built blind here, since I don't know
   if Neotec is staying in general e-commerce or pivoting to travel.

## Apply order

```bash
bench get-app https://github.com/frappe/shop
cp -r neotec-design/* apps/shop/   # merge, don't overwrite blindly — diff first
bash apps/shop/rename_to_neotec.sh apps/shop
bench build --app shop
bench --site yoursite migrate
bench --site yoursite set-config neotec_travel_llm_provider groq
bench --site yoursite set-config neotec_travel_llm_api_key gsk_xxx
bench --site yoursite execute shop.agent.setup.sync
```
