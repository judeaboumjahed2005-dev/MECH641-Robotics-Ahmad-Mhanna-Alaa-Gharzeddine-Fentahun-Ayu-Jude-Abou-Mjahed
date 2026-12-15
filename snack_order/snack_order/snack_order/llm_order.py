"""Turn a customer's message into a structured order with Gemini.

Needs:  pip install google-genai   and   export GEMINI_API_KEY=...
"""
import json
import os

SNACKS = ['kitkat', 'twix', 'mars', 'granola_bar']
MAX_QTY = 5          # per snack
MAX_TABLE = 10
MODEL = os.environ.get('GEMINI_MODEL', 'gemini-flash-latest')

SYSTEM = f"""You are the order taker of a robot snack bar.
Menu (use exactly these ids): kitkat, twix, mars, granola_bar.
"granola", "granola bar", "oat bar" -> granola_bar. "kit kat" -> kitkat.
Each snack: 1 to {MAX_QTY} pieces. Tables are numbered 1 to {MAX_TABLE}.
Read the whole conversation and return the customer's CURRENT order.
- status "complete": at least one menu item and a valid table number.
- status "need_info": something is missing or invalid (no table, unknown snack,
  quantity out of range). Ask for it in "reply" and keep the items understood so far.
- status "not_an_order": the message is not about ordering.
"reply": one short, friendly sentence to the customer. When complete, repeat the
order and the table. Never invent snacks that are not on the menu."""

SCHEMA = {
    'type': 'OBJECT',
    'properties': {
        'status': {'type': 'STRING', 'enum': ['complete', 'need_info', 'not_an_order']},
        'reply': {'type': 'STRING'},
        'items': {'type': 'ARRAY', 'items': {
            'type': 'OBJECT',
            'properties': {'snack': {'type': 'STRING', 'enum': SNACKS},
                           'qty': {'type': 'INTEGER'}},
            'required': ['snack', 'qty']}},
        'table': {'type': 'INTEGER', 'nullable': True},
    },
    'required': ['status', 'reply', 'items'],
}

_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client()          # reads GEMINI_API_KEY
    return _client


def ask_gemini(history):
    """history: list of {'role': 'user'|'assistant', 'content': str}. Returns a dict."""
    from google.genai import types
    contents = [{'role': 'model' if m['role'] == 'assistant' else 'user',
                 'parts': [{'text': str(m['content'])}]} for m in history]
    resp = _get_client().models.generate_content(
        model=MODEL, contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM, temperature=0,
            response_mime_type='application/json', response_schema=SCHEMA))
    return json.loads(resp.text)


def check(result):
    """Double-check the model's answer. Returns (order or None, reply)."""
    reply = result.get('reply', '')
    if result.get('status') != 'complete':
        return None, reply
    items = {}
    for it in result.get('items', []):
        s, q = it.get('snack'), it.get('qty')
        if s not in SNACKS or not isinstance(q, int) or not 1 <= q <= MAX_QTY:
            return None, f'Sorry, I can give 1 to {MAX_QTY} of each: {", ".join(SNACKS)}.'
        items[s] = items.get(s, 0) + q
    table = result.get('table')
    if not items:
        return None, 'What would you like? We have KitKat, Twix, Mars and granola bars.'
    if not isinstance(table, int) or not 1 <= table <= MAX_TABLE:
        return None, f'Which table are you at (1 to {MAX_TABLE})?'
    order = {'items': [{'snack': s, 'qty': q} for s, q in items.items()], 'table': table}
    return order, reply
