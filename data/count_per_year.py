import os
import json
from collections import Counter

data_path = r"c:\Users\sharm\Downloads\ques\data\merged_all.json"

try:
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    year_counts = Counter()
    
    for q in data:
        if "years" in q and isinstance(q["years"], list):
            for year in q["years"]:
                year_counts[year] += 1
                
    print(f"Total Unique Questions: {len(data)}")
    print("-" * 30)
    print(f"{'Year':<10} | {'Count':<5}")
    print("-" * 30)
    
    # Print sorted by year
    for year, count in sorted(year_counts.items(), key=lambda x: str(x[0])):
        print(f"{str(year):<10} | {count}")
        
except Exception as e:
    print(f"Error reading or parsing the data: {e}")
