"""AI trip-planning capability for the Neotec assistant.

Ports the *idea* behind tripmate_ai_LLM — "give me hotels + a day-by-day
itinerary as structured JSON" — onto the same flow.Tool pattern the rest of
neotec/agent/tools.py uses, instead of a fine-tuned model behind a separate
Gradio Space.

Why not the LoRA fine-tune this replaces:
  - tripmate's own huggingface_space/app.py never called the fine-tuned
    model; it returned a hardcoded stub, so there is no working inference
    path to port forward.
  - 627 training rows generated from a single template prompt across 10
    cities x 3 budgets x 5 interests is too narrow to reliably outperform a
    well-prompted general model, and it can't cover a destination it wasn't
    trained on.
  - A hosted model call is one HTTP request and no GPU, no fine-tuning
    pipeline, and no separate deployment to keep in sync with the app.

This tool is read-only: it proposes an itinerary, it does not book or
reserve anything. Keep it that way unless a "Neotec Trip" doctype is added
to hold a saved/priced itinerary.
"""

import json

import frappe
import requests
from flow import tool

# Site config:
#   bench --site yoursite set-config neotec_travel_llm_provider groq
#   bench --site yoursite set-config neotec_travel_llm_api_key <key>
#   bench --site yoursite set-config neotec_travel_llm_model llama-3.1-70b-versatile
PROVIDER_ENDPOINTS = {
	"groq": "https://api.groq.com/openai/v1/chat/completions",
	"openai": "https://api.openai.com/v1/chat/completions",
}

DEFAULT_MODELS = {
	"groq": "llama-3.1-70b-versatile",
	"openai": "gpt-4o-mini",
}

SYSTEM_PROMPT = (
	"You are a travel planner. Given a destination, trip length, budget level and "
	"interests, respond with ONLY a JSON object shaped like:\n"
	'{"hotels": [{"name": str, "area": str, "price_per_night_usd": number, "rating": number}], '
	'"itinerary": [{"day": number, "theme": str, "morning": str, "afternoon": str, "evening": str}]}\n'
	"Return exactly 3 hotels appropriate to the budget level, and one itinerary entry per day. "
	"No text before or after the JSON. No markdown fences."
)


@tool
def plan_trip(destination: str, days: int, budget: str, interests: list[str]) -> dict:
	"""Suggest a travel itinerary: a short hotel shortlist and a day-by-day plan.
	budget is "Cheap", "Mid-range" or "Luxury". interests is a list like
	["Culture", "Food"]. This only proposes a plan — it does not book anything."""
	provider = frappe.conf.get("neotec_travel_llm_provider", "groq")
	api_key = frappe.conf.get("neotec_travel_llm_api_key")
	if not api_key:
		frappe.throw(
			"Trip planning isn't configured yet. Set neotec_travel_llm_provider and "
			"neotec_travel_llm_api_key in site config."
		)
	model = frappe.conf.get("neotec_travel_llm_model") or DEFAULT_MODELS.get(provider)
	endpoint = PROVIDER_ENDPOINTS.get(provider)
	if not endpoint:
		frappe.throw(f"Unknown neotec_travel_llm_provider {provider!r}. Use one of {list(PROVIDER_ENDPOINTS)}.")

	user_prompt = (
		f"Plan a {budget} budget trip to {destination} for {days} day(s), "
		f"focused on: {', '.join(interests) or 'general sightseeing'}."
	)

	response = requests.post(
		endpoint,
		headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
		json={
			"model": model,
			"messages": [
				{"role": "system", "content": SYSTEM_PROMPT},
				{"role": "user", "content": user_prompt},
			],
			"response_format": {"type": "json_object"},
			"temperature": 0.4,
		},
		timeout=30,
	)
	response.raise_for_status()
	content = response.json()["choices"][0]["message"]["content"]

	try:
		plan = json.loads(content)
	except ValueError:
		frappe.throw("The travel model returned something that wasn't valid JSON. Try again.")

	plan["destination"] = destination
	plan["days"] = days
	plan["budget"] = budget
	plan["interests"] = interests
	return plan
