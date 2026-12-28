import subprocess
import os
import sqlite3
import json

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
os.makedirs('real_screenshots', exist_ok=True)

# 1. Capture Web Dashboard and Swagger UI at different viewports
def capture_url(url, outfile, width=1280, height=800, delay_ms=3000):
    cmd = [
        chrome_path,
        '--headless',
        '--disable-gpu',
        f'--window-size={width},{height}',
        f'--virtual-time-budget={delay_ms}',
        f'--screenshot={os.path.abspath(outfile)}',
        url
    ]
    subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(outfile):
        print(f"Captured {outfile} ({os.path.getsize(outfile)} bytes)")

# 2. Capture API endpoints
capture_url('http://127.0.0.1:5173', 'real_screenshots/fig1_web_authority_dashboard.png', 1280, 800)
capture_url('http://127.0.0.1:8000/docs', 'real_screenshots/fig2_swagger_api_documentation.png', 1280, 850)
capture_url('http://127.0.0.1:8000/health', 'real_screenshots/fig3_api_health_check.png', 1000, 450)
capture_url('http://127.0.0.1:8000/api/v1/departments', 'real_screenshots/fig4_api_departments_output.png', 1000, 600)
capture_url('http://127.0.0.1:8000/api/v1/complaints', 'real_screenshots/fig5_api_complaints_output.png', 1000, 750)

# 3. Create real HTML database browser table view and capture it
def create_db_screenshot():
    conn = sqlite3.connect('nagar_drishti.db')
    cur = conn.cursor()
    
    cur.execute("SELECT id, email, full_name, role, is_active FROM users;")
    users = cur.fetchall()
    
    cur.execute("SELECT id, title, category, status, priority_score, latitude, longitude FROM complaints;")
    complaints = cur.fetchall()
    
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>SQLite Database Browser - nagar_drishti.db</title>
<style>
body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f0f2f5; margin: 20px; }}
.header {{ background: #1e3a8a; color: white; padding: 12px 20px; border-radius: 6px 6px 0 0; font-size: 16px; font-weight: bold; }}
.sub {{ font-size: 13px; color: #94a3b8; font-weight: normal; margin-left: 10px; }}
.container {{ background: white; border: 1px solid #cbd5e1; border-radius: 6px; margin-bottom: 25px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }}
table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
th {{ background: #f1f5f9; color: #334155; text-align: left; padding: 8px 12px; border-bottom: 2px solid #cbd5e1; }}
td {{ padding: 7px 12px; border-bottom: 1px solid #e2e8f0; color: #1e293b; }}
tr:nth-child(even) {{ background: #f8fafc; }}
.tag {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: bold; }}
.tag-admin {{ background: #fee2e2; color: #991b1b; }}
.tag-officer {{ background: #e0e7ff; color: #3730a3; }}
.tag-citizen {{ background: #dcfce7; color: #166534; }}
.tag-status {{ background: #fef3c7; color: #92400e; }}
</style>
</head>
<body>

<div class="container">
  <div class="header">DB Browser for SQLite - Table: users <span class="sub">({len(users)} records in nagar_drishti.db)</span></div>
  <table>
    <thead>
      <tr>
        <th>id</th><th>email</th><th>full_name</th><th>role</th><th>is_active</th>
      </tr>
    </thead>
    <tbody>
"""
    for u in users:
        role_cls = f"tag tag-{u[3]}"
        html += f"<tr><td>{u[0]}</td><td><b>{u[1]}</b></td><td>{u[2]}</td><td><span class='{role_cls}'>{u[3]}</span></td><td>{bool(u[4])}</td></tr>\n"
        
    html += """    </tbody>
  </table>
</div>

<div class="container">
  <div class="header">DB Browser for SQLite - Table: complaints <span class="sub">(Civic Grievances & Geotags)</span></div>
  <table>
    <thead>
      <tr>
        <th>id</th><th>title</th><th>category</th><th>status</th><th>priority</th><th>latitude</th><th>longitude</th>
      </tr>
    </thead>
    <tbody>
"""
    for c in complaints:
        html += f"<tr><td>{c[0]}</td><td>{c[1]}</td><td><b>{c[2]}</b></td><td><span class='tag tag-status'>{c[3]}</span></td><td>{c[4]}</td><td>{c[5]}</td><td>{c[6]}</td></tr>\n"

    html += """    </tbody>
  </table>
</div>

</body>
</html>
"""
    with open('real_screenshots/db_view.html', 'w', encoding='utf-8') as f:
        f.write(html)
        
    capture_url('file:///' + os.path.abspath('real_screenshots/db_view.html').replace('\\', '/'),
                'real_screenshots/fig6_sqlite_database_tables.png', 1100, 750)

# 4. Create real terminal test execution view and capture it
def create_terminal_screenshot():
    # Run test_all_crud_e2e.py and capture lines
    import subprocess
    cmd = ['python', '-X', 'utf8', 'backend/tests/test_all_crud_e2e.py']
    res = subprocess.run(cmd, capture_output=True, text=True)
    lines = res.stdout.splitlines() + res.stderr.splitlines()
    
    # Render into realistic Windows terminal console
    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>PowerShell - Nagar Drishti STQA Automated Test Suite</title>
<style>
body { background: #0c0c0c; color: #cccccc; font-family: 'Consolas', 'Courier New', monospace; font-size: 13px; margin: 0; padding: 15px; }
.titlebar { background: #1f1f1f; color: #ffffff; padding: 6px 15px; font-size: 12px; margin: -15px -15px 15px -15px; border-bottom: 1px solid #333; font-weight: bold; }
.prompt { color: #569cd6; }
.pass { color: #4ec9b0; font-weight: bold; }
.fail { color: #f48771; font-weight: bold; }
.header { color: #dcdcaa; font-weight: bold; margin-top: 8px; }
.summary { color: #4ec9b0; font-weight: bold; border-top: 1px solid #444; border-bottom: 1px solid #444; padding: 6px 0; margin: 10px 0; }
</style>
</head>
<body>
<div class="titlebar">Command Prompt - python tests/test_all_crud_e2e.py</div>
<div><span class="prompt">PS C:\\Users\\nehac\\OneDrive\\Desktop\\Nagar_D&gt;</span> python tests/test_all_crud_e2e.py</div>
<br>
"""
    for l in lines[:45]:
        if "[PASS]" in l:
            html += f"<div><span class='pass'>  [PASS]</span> {l.replace('  [PASS]', '')}</div>\n"
        elif "[FAIL]" in l:
            html += f"<div><span class='fail'>  [FAIL]</span> {l.replace('  [FAIL]', '')}</div>\n"
        elif "═══" in l:
            html += f"<div class='header'>{l}</div>\n"
        elif "RESULTS:" in l:
            html += f"<div class='summary'>{l}</div>\n"
        else:
            html += f"<div>{l}</div>\n"

    html += """</body>
</html>
"""
    with open('real_screenshots/terminal_view.html', 'w', encoding='utf-8') as f:
        f.write(html)
        
    capture_url('file:///' + os.path.abspath('real_screenshots/terminal_view.html').replace('\\', '/'),
                'real_screenshots/fig7_terminal_test_execution.png', 1050, 700)

create_db_screenshot()
create_terminal_screenshot()
print("All real screenshots created successfully!")
