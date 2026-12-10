"""Check model providers data from NEURON backend."""
import urllib.request
import json

BASE = "http://127.0.0.1:8765/api/v1"

try:
    with urllib.request.urlopen(BASE + "/models/providers", timeout=10) as r:
        providers = json.loads(r.read().decode())
    print(f"Providers: {len(providers)}")
    for p in providers:
        free_models = [m for m in p.get('models', []) if m.get('is_free_tier')]
        print(f"  {p['name']} ({p['provider_type']})")
        print(f"    enabled={p['enabled']} health={p['health_status']} has_key={p.get('has_api_key', False)}")
        print(f"    allow_paid={p.get('allow_paid', False)} quota_exhausted={p.get('quota_exhausted', False)}")
        print(f"    total_models={len(p.get('models', []))} free_models={len(free_models)}")
        for m in free_models[:3]:
            print(f"      - {m.get('model_id')} ({m.get('display_name')}) free={m.get('is_free_tier')}")
except Exception as e:
    print(f"ERROR: {e}")

try:
    with urllib.request.urlopen(BASE + "/models/settings", timeout=10) as r:
        settings = json.loads(r.read().decode())
    print(f"\nModel settings: {settings}")
except Exception as e:
    print(f"ERROR settings: {e}")