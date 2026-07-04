import PyPDF2
import re

# Extract text from PDF
pdf = open('snr_maths_methods_25_syll.pdf', 'rb')
reader = PyPDF2.PdfReader(pdf)
text = ''
for page in reader.pages:
    text += page.extract_text() + '\n'

heading_re = re.compile(r'^\s*(?:Unit|UNIT|Chapter|CHAPTER)\s+([0-9]+|[IVXLCivxlc]+)\s*[:\.\-\)]?\s*(.*)$', re.IGNORECASE)
topic_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Topic\s*\d+\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)

lines = text.splitlines()
seen_units = set()
all_units = []
i = 0

while i < len(lines):
    ln = lines[i].strip()
    m = heading_re.match(ln)
    if m:
        num = m.group(1)
        title = m.group(2).strip()
        
        # Skip TOC entries and duplicates
        if '.....' in ln or re.search(r'\s+\d+\s*$', ln) or num in seen_units:
            i += 1
            continue
        
        seen_units.add(num)
        
        # Collect topics
        j = i + 1
        topics = []
        seen_topics = set()
        count = 0
        
        while j < len(lines) and count < 150:
            nxt = lines[j].strip()
            m2 = heading_re.match(nxt)
            if m2 and m2.group(1) != num:
                break
            
            tm = topic_re.match(nxt)
            if tm:
                topic_name = tm.group(1).strip()
                # Clean topic name
                topic_name = re.sub(r'\.{2,}.*$', '', topic_name)
                topic_name = re.sub(r'\s+\d+\s*$', '', topic_name)
                topic_name = re.sub(r'\s*\.\s*$', '', topic_name)
                topic_name = re.sub(r'\s+', ' ', topic_name).strip()
                
                if len(topic_name) > 3 and len(topic_name) < 100:
                    # Normalize key for deduplication
                    key = re.sub(r'[^\w]', '', topic_name.lower())
                    if key not in seen_topics:
                        seen_topics.add(key)
                        topics.append(topic_name)
            
            j += 1
            count += 1
        
        all_units.append({'num': num, 'title': title, 'topics': topics})
        i = j
        continue
    i += 1

# Print results
print('=' * 70)
print('EXTRACTED STRUCTURE FROM Mathematical Methods 2025 PDF')
print('=' * 70)

for u in all_units:
    print(f'\nUnit {u["num"]}: {u["title"]}')
    for idx, t in enumerate(u['topics'], 1):
        print(f'  {idx}. {t}')
    print(f'  --> {len(u["topics"])} topics extracted')

print(f'\n' + '=' * 70)
print(f'SUMMARY: {len(all_units)} units, {sum(len(u["topics"]) for u in all_units)} topics total')
print('=' * 70)
