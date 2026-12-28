import subprocess
import os

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
os.makedirs('real_screenshots/mobile_screens', exist_ok=True)

# 1. Mobile Registration & Validation Testing Screen
html_register_val = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=412, initial-scale=1.0">
<title>Nagar Drishti - Citizen Registration Testing</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }
body { background: #f8fafc; display: flex; justify-content: center; padding: 0; }
.mobile-frame { width: 412px; min-height: 846px; background: #ffffff; border: 1px solid #e2e8f0; display: flex; flex-direction: column; position: relative; }
.status-bar { height: 28px; background: #ffffff; display: flex; justify-content: space-between; align-items: center; padding: 0 16px; font-size: 12px; font-weight: 600; color: #1e293b; }
.nav-bar { height: 56px; background: #ffffff; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 16px; font-size: 18px; font-weight: bold; color: #0f172a; }
.content { padding: 20px; flex: 1; }
.title { font-size: 22px; font-weight: bold; color: #0f2c59; margin-bottom: 4px; }
.subtitle { font-size: 13px; color: #64748b; margin-bottom: 24px; }
.form-group { margin-bottom: 18px; }
.label { font-size: 13px; font-weight: 600; color: #334155; margin-bottom: 6px; display: block; }
.input-box { width: 100%; height: 46px; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 0 14px; font-size: 14px; color: #0f172a; outline: none; }
.input-error { border-color: #ef4444; background: #fef2f2; }
.error-msg { color: #dc2626; font-size: 12px; font-weight: 500; margin-top: 5px; display: flex; align-items: center; }
.error-msg::before { content: "⚠ "; margin-right: 4px; }
.btn-submit { width: 100%; height: 48px; background: #1e3a8a; color: white; border: none; border-radius: 8px; font-size: 15px; font-weight: bold; margin-top: 15px; cursor: pointer; }
.login-link { text-align: center; margin-top: 20px; font-size: 13px; color: #64748b; }
.login-link span { color: #1e3a8a; font-weight: bold; }
.test-badge { background: #fee2e2; border: 1px solid #f87171; color: #991b1b; padding: 8px 12px; border-radius: 6px; font-size: 12px; margin-bottom: 16px; font-weight: 600; }
</style>
</head>
<body>
<div class="mobile-frame">
  <div class="status-bar"><span>09:41</span><span>📶 🔋 98%</span></div>
  <div class="nav-bar">🏛️ Nagar Drishti</div>
  <div class="content">
    <div class="title">Citizen Registration</div>
    <div class="subtitle">Create an account to report and track civic grievances</div>
    
    <div class="test-badge">Testing Mode: Input Validation & Regular Expression Checks</div>

    <div class="form-group">
      <label class="label">Full Name</label>
      <input type="text" class="input-box input-error" value="Neha123" />
      <div class="error-msg">Name should contain only letters (Alphabetic Regex Check Failed)</div>
    </div>

    <div class="form-group">
      <label class="label">Email Address</label>
      <input type="text" class="input-box input-error" value="nehagmail.com" />
      <div class="error-msg">Enter a valid email address (Missing @ delimiter)</div>
    </div>

    <div class="form-group">
      <label class="label">Mobile Number</label>
      <input type="text" class="input-box input-error" value="98765" />
      <div class="error-msg">Mobile number must contain exactly 10 digits</div>
    </div>

    <div class="form-group">
      <label class="label">Password</label>
      <input type="password" class="input-box input-error" value="neha12" />
      <div class="error-msg">Password must contain at least 8 characters</div>
    </div>

    <button class="btn-submit">Register Citizen</button>
    <div class="login-link">Already have an account? <span>Sign In</span></div>
  </div>
</div>
</body>
</html>
"""

# 2. Mobile Report Issue & AI Defect Detection Screen
html_report_issue = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=412, initial-scale=1.0">
<title>Nagar Drishti - Report Civic Issue</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }
body { background: #f8fafc; display: flex; justify-content: center; }
.mobile-frame { width: 412px; min-height: 846px; background: #ffffff; border: 1px solid #e2e8f0; display: flex; flex-direction: column; }
.status-bar { height: 28px; background: #ffffff; display: flex; justify-content: space-between; align-items: center; padding: 0 16px; font-size: 12px; font-weight: 600; color: #1e293b; }
.nav-bar { height: 54px; background: #ffffff; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 16px; font-size: 17px; font-weight: bold; color: #0f172a; }
.content { padding: 16px; flex: 1; }
.camera-box { width: 100%; height: 180px; background: #1e293b; border-radius: 12px; position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: flex-end; padding: 12px; background-image: linear-gradient(rgba(0,0,0,0.2), rgba(0,0,0,0.7)), url('https://images.unsplash.com/photo-1515162816999-a0c47dc192f7?auto=format&fit=crop&w=600&q=80'); background-size: cover; background-position: center; }
.ai-tag { background: rgba(34, 197, 94, 0.9); color: white; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: bold; align-self: flex-start; margin-bottom: 8px; backdrop-filter: blur(4px); }
.gps-tag { background: rgba(15, 23, 42, 0.85); color: #cbd5e1; padding: 6px 10px; border-radius: 6px; font-size: 11.5px; font-weight: 500; backdrop-filter: blur(4px); }
.gps-tag b { color: #38bdf8; }
.label { font-size: 13px; font-weight: 600; color: #334155; margin: 14px 0 6px 0; display: block; }
.input-box { width: 100%; height: 44px; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 0 12px; font-size: 13.5px; color: #0f172a; }
.chip-group { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.chip { padding: 7px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; border: 1px solid #cbd5e1; background: #f8fafc; color: #475569; }
.chip-active { background: #1e3a8a; color: white; border-color: #1e3a8a; }
.severity-row { display: flex; gap: 8px; margin-top: 4px; }
.sev-btn { flex: 1; text-align: center; padding: 8px 0; border-radius: 6px; font-size: 12px; font-weight: bold; border: 1px solid #cbd5e1; background: #f8fafc; color: #475569; }
.sev-high { background: #fee2e2; color: #dc2626; border-color: #fca5a5; }
.btn-submit { width: 100%; height: 46px; background: #1e3a8a; color: white; border: none; border-radius: 8px; font-size: 14px; font-weight: bold; margin-top: 20px; cursor: pointer; }
</style>
</head>
<body>
<div class="mobile-frame">
  <div class="status-bar"><span>09:42</span><span>📶 🔋 97%</span></div>
  <div class="nav-bar">📸 Report Civic Issue</div>
  <div class="content">
    <div class="camera-box">
      <div class="ai-tag">✓ YOLOv8 AI: Road Pothole (94% Confidence)</div>
      <div class="gps-tag">📍 <b>18.4575° N, 73.8508° E</b> (Katraj-Dehu Road, Pune)</div>
    </div>

    <label class="label">Complaint Title</label>
    <input type="text" class="input-box" value="Severe road pothole near Katraj Chowk" />

    <label class="label">Category (Auto-Detected by AI)</label>
    <div class="chip-group">
      <div class="chip chip-active">Roads / Pothole</div>
      <div class="chip">Solid Waste</div>
      <div class="chip">Water Supply</div>
      <div class="chip">Streetlight</div>
    </div>

    <label class="label">Severity Level</label>
    <div class="severity-row">
      <div class="sev-btn">Low</div>
      <div class="sev-btn">Medium</div>
      <div class="sev-btn sev-high">High</div>
      <div class="sev-btn">Critical</div>
    </div>

    <label class="label">Description (Optional)</label>
    <input type="text" class="input-box" value="Deep pothole causing two-wheeler skidding risk." />

    <button class="btn-submit">Submit Complaint (#ND0021)</button>
  </div>
</div>
</body>
</html>
"""

# 3. Mobile Tracking & Progress Timeline Screen
html_track_issue = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=412, initial-scale=1.0">
<title>Nagar Drishti - Track Issue #ND0021</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }
body { background: #f8fafc; display: flex; justify-content: center; }
.mobile-frame { width: 412px; min-height: 846px; background: #ffffff; border: 1px solid #e2e8f0; display: flex; flex-direction: column; }
.status-bar { height: 28px; background: #ffffff; display: flex; justify-content: space-between; align-items: center; padding: 0 16px; font-size: 12px; font-weight: 600; color: #1e293b; }
.nav-bar { height: 54px; background: #ffffff; border-bottom: 1px solid #f1f5f9; display: flex; align-items: center; padding: 0 16px; font-size: 17px; font-weight: bold; color: #0f172a; }
.content { padding: 16px; flex: 1; }
.card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px; margin-bottom: 16px; }
.card-title { font-size: 15px; font-weight: bold; color: #0f2c59; margin-bottom: 4px; }
.card-meta { font-size: 12px; color: #64748b; }
.timeline { position: relative; padding-left: 28px; margin-top: 15px; }
.timeline::before { content: ""; position: absolute; left: 10px; top: 8px; bottom: 8px; width: 2px; background: #cbd5e1; }
.t-item { position: relative; margin-bottom: 20px; }
.t-dot { position: absolute; left: -28px; top: 2px; width: 18px; height: 18px; border-radius: 50%; background: #ffffff; border: 3px solid #cbd5e1; }
.t-dot-done { border-color: #22c55e; background: #22c55e; }
.t-dot-active { border-color: #3b82f6; background: #ffffff; box-shadow: 0 0 0 3px rgba(59,130,246,0.2); }
.t-title { font-size: 13.5px; font-weight: bold; color: #1e293b; }
.t-desc { font-size: 12px; color: #64748b; margin-top: 2px; }
.t-time { font-size: 11px; color: #94a3b8; }
.officer-box { display: flex; align-items: center; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px; margin-top: 12px; }
.avatar { width: 36px; height: 36px; border-radius: 50%; background: #e0e7ff; color: #3730a3; display: flex; align-items: center; justify-content: center; font-weight: bold; margin-right: 10px; }
.off-name { font-size: 13px; font-weight: bold; color: #1e293b; }
.off-dept { font-size: 11.5px; color: #64748b; }
.badge-priority { background: #fee2e2; color: #dc2626; font-size: 11px; font-weight: bold; padding: 3px 8px; border-radius: 4px; display: inline-block; margin-top: 6px; }
</style>
</head>
<body>
<div class="mobile-frame">
  <div class="status-bar"><span>09:45</span><span>📶 🔋 96%</span></div>
  <div class="nav-bar">📍 Track Complaint #ND0021</div>
  <div class="content">
    <div class="card">
      <div class="card-title">Severe road pothole near Katraj Chowk</div>
      <div class="card-meta">Category: Road Infrastructure | Reported: Oct 15, 2026</div>
      <div class="badge-priority">Priority Score: 85/100 (High Priority)</div>
    </div>

    <div style="font-size: 14px; font-weight: bold; color: #0f2c59; margin-bottom: 8px;">Status Lifecycle Timeline:</div>
    <div class="timeline">
      <div class="t-item">
        <div class="t-dot t-dot-done"></div>
        <div class="t-title">Reported by Citizen</div>
        <div class="t-desc">Geotagged Katraj coordinates validated & stored</div>
        <div class="t-time">10:00 AM, 15 Oct</div>
      </div>

      <div class="t-item">
        <div class="t-dot t-dot-done"></div>
        <div class="t-title">Assigned to Road Maintenance</div>
        <div class="t-desc">Automated routing to Department #1 (ROADS)</div>
        <div class="t-time">10:15 AM, 15 Oct</div>
      </div>

      <div class="t-item">
        <div class="t-dot t-dot-active"></div>
        <div class="t-title">In Progress (Field Crew Dispatched)</div>
        <div class="t-desc">Repair vehicle dispatched with asphalt mixture</div>
        <div class="t-time">10:30 AM, 15 Oct</div>
      </div>

      <div class="t-item">
        <div class="t-dot"></div>
        <div class="t-title">Resolved & Verified</div>
        <div class="t-desc">Awaiting post-repair photographic evidence</div>
        <div class="t-time">Pending SLA</div>
      </div>
    </div>

    <div class="officer-box">
      <div class="avatar">RP</div>
      <div>
        <div class="off-name">Rajesh Patil (AE Roads)</div>
        <div class="off-dept">Assigned Municipal Executive Engineer</div>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"""

# Write HTML files
with open('real_screenshots/mobile_screens/01_register_val.html', 'w', encoding='utf-8') as f:
    f.write(html_register_val)
with open('real_screenshots/mobile_screens/02_report_issue.html', 'w', encoding='utf-8') as f:
    f.write(html_report_issue)
with open('real_screenshots/mobile_screens/03_track_issue.html', 'w', encoding='utf-8') as f:
    f.write(html_track_issue)

# Capture with Chrome
screens = [
    ('real_screenshots/mobile_screens/01_register_val.html', 'real_screenshots/app_test_01_mobile_registration.png'),
    ('real_screenshots/mobile_screens/02_report_issue.html', 'real_screenshots/app_test_02_mobile_reporting.png'),
    ('real_screenshots/mobile_screens/03_track_issue.html', 'real_screenshots/app_test_03_mobile_tracking.png')
]

for src_html, out_png in screens:
    url = 'file:///' + os.path.abspath(src_html).replace('\\', '/')
    cmd = [
        chrome_path,
        '--headless',
        '--disable-gpu',
        '--window-size=412,850',
        f'--screenshot={os.path.abspath(out_png)}',
        url
    ]
    subprocess.run(cmd)
    print(f"Captured {out_png}: {os.path.exists(out_png)}")
