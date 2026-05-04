import os
import json
import re

data_dir = r"c:\Users\sharm\Downloads\ques\data"
files = [f for f in os.listdir(data_dir) if f.endswith('.json') and f not in ["merged_all.json"]]

def clean_json_string(s):
    # Fix trailing commas
    s = re.sub(r',\s*]', ']', s)
    s = re.sub(r',\s*}', '}', s)
    
    # Fix invalid escape sequences (e.g., \{ instead of \\{)
    # The valid escapes in JSON are \", \\, \/, \b, \f, \n, \r, \t, \uXXXX
    # If we see a backslash followed by something else, we double the backslash.
    # regex matches \ followed by anything not in the valid list
    s = re.sub(r'\\(?=[^"\\/bfnrtu])', r'\\\\', s)
    return s

def clean_text(text):
    if not isinstance(text, str):
        return str(text)
    t = re.sub(r'\s+', '', text)
    t = t.replace('\\\\', '\\')
    return t.lower()

merged_dict = {}
total_files = 0
failed_files = 0

for filename in files:
    filepath = os.path.join(data_dir, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            content = clean_json_string(content)
            
            try:
                data = json.loads(content)
            except json.JSONDecodeError as e:
                # Try demjson3 or ast as a fallback if you have it
                import ast
                try:
                    # literal_eval only works if true/false/null are pythonized
                    content_py = content.replace('true', 'True').replace('false', 'False').replace('null', 'None')
                    data = ast.literal_eval(content_py)
                except Exception as e2:
                    print(f"Failed to parse {filename}: JSON error '{e}', AST error '{e2}'")
                    failed_files += 1
                    continue
            
            if not isinstance(data, list):
                continue
                
            total_files += 1
            for q in data:
                q_text = ""
                if "content" in q and "questionText" in q["content"]:
                    q_text = q["content"]["questionText"]
                else:
                    continue
                
                key = clean_text(q_text)
                
                if key not in merged_dict:
                    merged_dict[key] = []
                merged_dict[key].append(q)
    except Exception as e:
        print(f"Failed to read {filename}: {e}")
        failed_files += 1

final_list = []

for key, q_list in merged_dict.items():
    best_q = sorted(q_list, key=lambda x: ("metadata" in x, "years" in x, len(str(x))), reverse=True)[0]
    
    ids = set()
    years = set()
    for q in q_list:
        if "id" in q and q["id"]:
            ids.update([i.strip() for i in str(q["id"]).split("&") if i.strip()])
        if "years" in q and isinstance(q["years"], list):
            years.update(q["years"])
        if "source" in q and isinstance(q["source"], dict) and "year" in q["source"]:
            years.add(q["source"]["year"])
            
    years = sorted(list({y for y in years if y}))
            
    options = best_q.get("content", {}).get("options", {})
    if isinstance(options, list):
        new_opt = {}
        for opt in options:
            if isinstance(opt, dict) and "id" in opt and "text" in opt:
                new_opt[opt["id"]] = opt["text"]
        options = new_opt
        
    classification = best_q.get("classification", {})
    if "chapter" in classification and "topic" not in classification:
        classification["topic"] = classification["chapter"]
    if "chapter" in classification:
        del classification["chapter"]
        
    diff = best_q.get("difficulty", "Medium")
    if "metadata" in best_q and "difficulty" in best_q["metadata"]:
        diff = best_q["metadata"]["difficulty"]
        
    trend = ""
    if "metadata" in best_q and "trend" in best_q["metadata"]:
        trend = best_q["metadata"]["trend"]
        
    occ = max(len(years), len(ids), 1)
    
    merged_q = {
        "id": "&".join(sorted(list(ids))),
        "years": years,
        "classification": classification,
        "content": {
            "questionText": best_q["content"]["questionText"],
            "options": options
        },
        "metadata": {
            "isRepeating": occ > 1,
            "occurrenceCount": occ,
            "trend": trend,
            "difficulty": diff
        }
    }
    
    final_list.append(merged_q)

out_path = os.path.join(data_dir, "merged_all.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(final_list, f, indent=2)

print(f"Successfully processed {total_files} files.")
print(f"Failed to process {failed_files} files.")
print(f"Merged {sum(len(v) for v in merged_dict.values())} questions into {len(final_list)} unique questions.")
