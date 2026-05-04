import json

data = json.load(open('merged_all.json', encoding='utf-8'))
modern_years = list(range(2017, 2027))
pca_qs = [q for q in data if any(y in modern_years for y in q.get('years', []))]

repeating = [q for q in pca_qs if q.get('metadata', {}).get('isRepeating')]
repeating = sorted(repeating, key=lambda x: -x.get('metadata', {}).get('occurrenceCount', 1))

for q in repeating[:20]:
    occ = q['metadata']['occurrenceCount']
    text = q['content']['questionText'][:50].replace('\n', ' ')
    print(f"{q['id']} || {text}")
