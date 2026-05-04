import os
import json
import re
from collections import defaultdict
import difflib

data_path = r"c:\Users\sharm\Downloads\ques\data\merged_all.json"

def clean_text(text):
    if not isinstance(text, str):
        return str(text)
    t = re.sub(r'\s+', '', text)
    t = t.replace('\\\\', '\\')
    return t.lower()

def get_options_str(options):
    if not isinstance(options, dict):
        return ""
    # Sort options by key and concatenate values
    opt_strs = []
    for k in sorted(options.keys()):
        opt_strs.append(clean_text(str(options[k])))
    return "".join(opt_strs)

try:
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    print(f"Original question count: {len(data)}")
    
    # We will deduplicate based on:
    # 1. Exact match of cleaned questionText
    # 2. If cleaned questionText is very similar AND options match exactly.
    # For simplicity, let's just use a combined key of cleaned questionText and cleaned options.
    # Actually, previous script only used questionText. Let's see if there are duplicates with slightly different questionText but same options.
    
    merged_data = []
    merged_indices = set()
    
    for i in range(len(data)):
        if i in merged_indices:
            continue
            
        base_q = data[i]
        base_text = clean_text(base_q.get("content", {}).get("questionText", ""))
        base_opts = get_options_str(base_q.get("content", {}).get("options", {}))
        
        # Collect all duplicates for base_q
        duplicates = [base_q]
        merged_indices.add(i)
        
        for j in range(i + 1, len(data)):
            if j in merged_indices:
                continue
                
            cmp_q = data[j]
            cmp_text = clean_text(cmp_q.get("content", {}).get("questionText", ""))
            cmp_opts = get_options_str(cmp_q.get("content", {}).get("options", {}))
            
            # Check for duplicate
            is_dup = False
            if base_text == cmp_text:
                is_dup = True
            elif base_opts and base_opts == cmp_opts:
                # Options are exactly the same, let's check text similarity
                similarity = difflib.SequenceMatcher(None, base_text, cmp_text).ratio()
                if similarity > 0.85: # 85% similar text with identical options is almost certainly a duplicate
                    is_dup = True
            
            if is_dup:
                duplicates.append(cmp_q)
                merged_indices.add(j)
                
        # Merge the duplicates into the first entry
        if len(duplicates) > 1:
            ex_ids = set()
            ex_years = set()
            for q in duplicates:
                ex_ids.update([id_str.strip() for id_str in str(q.get("id", "")).split("&") if id_str.strip()])
                ex_years.update(q.get("years", []))
                
            base_q["id"] = "&".join(sorted(list(ex_ids)))
            base_q["years"] = sorted(list(ex_years))
            
            occ = max(len(base_q["years"]), len(ex_ids), 1)
            base_q["metadata"]["occurrenceCount"] = occ
            base_q["metadata"]["isRepeating"] = occ > 1
            
        merged_data.append(base_q)
        
    print(f"Count after deduplication: {len(merged_data)}")
    
    with open(data_path, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=2)
        
    print("Successfully deduplicated and updated merged_all.json.")
        
except Exception as e:
    print(f"Error reading or parsing the data: {e}")
