import subprocess
import os

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

cmd = ['python', '-m', 'pytest', 'backend/tests/test_auth.py', 'backend/tests/test_complaints.py', '-v']
res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
lines = (res.stdout + '\n' + res.stderr).splitlines()

html_parts = [
    '<!DOCTYPE html><html><head><meta charset="utf-8">',
    '<title>Command Prompt - Pytest Test Suite</title>',
    '<style>',
    'body { background: #0c0c0c; color: #cccccc; font-family: "Consolas", "Courier New", monospace; font-size: 13px; margin: 0; padding: 15px; }',
    '.titlebar { background: #1f1f1f; color: #ffffff; padding: 6px 15px; font-size: 12px; margin: -15px -15px 15px -15px; border-bottom: 1px solid #333; font-weight: bold; }',
    '.prompt { color: #569cd6; }',
    '.pass { color: #4ec9b0; font-weight: bold; }',
    '.fail { color: #f48771; font-weight: bold; }',
    '.header { color: #dcdcaa; font-weight: bold; margin-top: 8px; }',
    '</style></head><body>',
    '<div class="titlebar">Command Prompt - pytest backend/tests -v</div>',
    '<div><span class="prompt">PS C:\\Users\\nehac\\OneDrive\\Desktop\\Nagar_D&gt;</span> pytest backend/tests/test_auth.py backend/tests/test_complaints.py -v</div><br>'
]

for l in lines[:50]:
    escaped = l.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    if 'PASSED' in escaped:
        html_parts.append(f'<div><span class="pass">{escaped}</span></div>')
    elif 'FAILED' in escaped or 'ERROR' in escaped:
        html_parts.append(f'<div><span class="fail">{escaped}</span></div>')
    elif '===' in escaped:
        html_parts.append(f'<div class="header">{escaped}</div>')
    else:
        html_parts.append(f'<div>{escaped}</div>')

html_parts.append('</body></html>')

with open('real_screenshots/terminal_view.html', 'w', encoding='utf-8') as f:
    f.write('\n'.join(html_parts))

capture_cmd = [
    chrome_path,
    '--headless',
    '--disable-gpu',
    '--window-size=1100,700',
    '--virtual-time-budget=2000',
    '--screenshot=' + os.path.abspath('real_screenshots/fig7_terminal_test_execution.png'),
    'file:///' + os.path.abspath('real_screenshots/terminal_view.html').replace('\\', '/')
]
subprocess.run(capture_cmd)
print('Fig 7 captured:', os.path.exists('real_screenshots/fig7_terminal_test_execution.png'))
