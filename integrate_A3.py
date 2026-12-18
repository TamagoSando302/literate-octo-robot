import re

# Read the current v12 HTML
with open('/sdcard/Download/mech_strike_v12.html', 'r') as f:
    html = f.read()

# Read new A object
with open('A_new_v3.js', 'r') as f:
    new_A = f.read()

# Find and replace the A object in the main script
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL)
main_script = scripts[1]

# Find const A=
a_start = main_script.find('const A=')
if a_start == -1:
    a_start = main_script.find('A={')

brace_count = 0
a_end = a_start
for i, ch in enumerate(main_script[a_start:], start=a_start):
    if ch == '{':
        brace_count += 1
    elif ch == '}':
        brace_count -= 1
        if brace_count == 0:
            a_end = i + 1
            break

print(f'A starts at: {a_start}, ends at: {a_end}, length: {a_end - a_start}')

# Replace A object
new_main_script = main_script[:a_start] + new_A + main_script[a_end:]

# Rebuild HTML
new_html = html.replace(scripts[1], new_main_script)

# Save as v13
with open('/sdcard/Download/mech_strike_v13.html', 'w') as f:
    f.write(new_html)

print(f'Saved to /sdcard/Download/mech_strike_v13.html ({len(new_html)} chars)')

# Save extracted script for verification
with open('extracted_main_v13.js', 'w') as f:
    f.write(new_main_script)

print('Saved extracted_main_v13.js for verification')