import json
from collections import Counter, defaultdict

data = json.load(open('merged_all.json', encoding='utf-8'))

modern_years = list(range(2017, 2027))
pca_qs = [q for q in data if any(y in modern_years for y in q.get('years', []))]

print(f'Total PCA questions (2017-2026): {len(pca_qs)}')
print()

# Topic frequency
topic_counts = Counter()
for q in pca_qs:
    t = q.get('classification', {}).get('topic', 'Unknown')
    topic_counts[t] += 1

print('=== TOPIC FREQUENCY (2017-2026) ===')
for topic, count in topic_counts.most_common():
    print(f'  {count:3d}  {topic}')
print()

# Subject distribution
subj_counts = Counter()
for q in pca_qs:
    s = q.get('classification', {}).get('subject', 'Unknown')
    subj_counts[s] += 1

print('=== SUBJECT DISTRIBUTION ===')
for s, c in subj_counts.most_common():
    pct = c/len(pca_qs)*100
    print(f'  {c:3d} ({pct:.1f}%)  {s}')
print()

# Year x Topic pivot
year_topic = defaultdict(Counter)
for q in pca_qs:
    topic = q.get('classification', {}).get('topic', 'Unknown')
    for y in q.get('years', []):
        if y in modern_years:
            year_topic[y][topic] += 1

print('=== YEAR x TOP TOPICS ===')
for y in sorted(year_topic.keys()):
    top = year_topic[y].most_common(5)
    top_str = ', '.join([f'{t}({c})' for t, c in top])
    print(f'  {y}: {top_str}')
print()

# Recent (2021+)
recent_qs = [q for q in pca_qs if any(y >= 2021 for y in q.get('years', []))]
recent_topics = Counter()
for q in recent_qs:
    t = q.get('classification', {}).get('topic', 'Unknown')
    recent_topics[t] += 1

print('=== RECENT TOPICS (2021-2026) ===')
for topic, count in recent_topics.most_common():
    print(f'  {count:3d}  {topic}')
print()

# Difficulty
diff_counts = Counter()
for q in pca_qs:
    d = q.get('metadata', {}).get('difficulty', 'Unknown')
    diff_counts[d] += 1
print('=== DIFFICULTY ===')
for d, c in diff_counts.most_common():
    print(f'  {c}  {d}')
print()

# Repeating questions
repeating = [q for q in pca_qs if q.get('metadata', {}).get('isRepeating')]
print(f'Repeating questions in modern era: {len(repeating)}')
print()
for q in sorted(repeating, key=lambda x: -x.get('metadata', {}).get('occurrenceCount', 1))[:15]:
    occ = q['metadata']['occurrenceCount']
    text = q['content']['questionText'][:70]
    print(f'  [{occ}x] {text}')
