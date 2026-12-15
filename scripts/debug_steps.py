import sys, json
sys.path.insert(0, '.')

with open('data/steps.json', encoding='utf-8') as f:
    data = json.load(f)

for s in data['steps'][:5]:
    print(f"Order {s['order']}: {s['name']} → next: {s.get('next_step')}")