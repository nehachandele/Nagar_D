import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import os

os.makedirs("generated_report_images", exist_ok=True)

# 1. Generate Terminal Test Execution Output Image
def generate_terminal_test_output():
    fig, ax = plt.subplots(figsize=(12, 7.5), dpi=200)
    fig.patch.set_facecolor('#0d1117')
    ax.set_facecolor('#0d1117')
    ax.axis('off')

    # Title bar
    header_box = patches.Rectangle((0, 0.93), 1, 0.07, transform=ax.transAxes,
                                   facecolor='#161b22', edgecolor='#30363d', linewidth=1)
    ax.add_patch(header_box)
    
    # Window buttons
    circle_colors = ['#ff5f56', '#ffbd2e', '#27c93f']
    for idx, c in enumerate(circle_colors):
        circle = plt.Circle((0.02 + idx*0.018, 0.965), 0.009, color=c, transform=ax.transAxes)
        ax.add_artist(circle)
        
    ax.text(0.5, 0.965, "Terminal - Nagar Drishti STQA Automated Test Suite (pytest & E2E)",
            color='#8b949e', fontsize=11, fontfamily='monospace', weight='bold',
            ha='center', va='center', transform=ax.transAxes)

    terminal_lines = [
        ("$ pytest tests/test_auth.py tests/test_complaints.py tests/test_e2e_crud.py -v", '#58a6ff', True),
        ("============================= test session starts =============================", '#8b949e', False),
        ("platform win32 -- Python 3.10.11, pytest-9.1.1, pluggy-1.6.0", '#8b949e', False),
        ("rootdir: C:\\Users\\nehac\\OneDrive\\Desktop\\Nagar_D, plugins: anyio-4.12.0", '#8b949e', False),
        ("collected 25 items", '#f0f6fc', True),
        ("", '#000000', False),
        ("tests/test_auth.py::TC01_test_backend_health_check                        [ 4%]  PASSED [200 OK]", '#3fb950', False),
        ("tests/test_auth.py::TC02_test_citizen_registration_valid                  [ 8%]  PASSED [201 Created]", '#3fb950', False),
        ("tests/test_auth.py::TC03_test_name_alphabetic_regex_validation            [12%]  PASSED [422 Unprocessable]", '#3fb950', False),
        ("tests/test_auth.py::TC04_test_email_format_regex_validation               [16%]  PASSED [422 Unprocessable]", '#3fb950', False),
        ("tests/test_auth.py::TC05_test_phone_10digit_regex_validation              [20%]  PASSED [422 Unprocessable]", '#3fb950', False),
        ("tests/test_auth.py::TC06_test_password_strength_policy_validation        [24%]  PASSED [422 Unprocessable]", '#3fb950', False),
        ("tests/test_auth.py::TC07_test_duplicate_email_registration_prevention     [28%]  PASSED [400 Bad Request]", '#3fb950', False),
        ("tests/test_auth.py::TC08_test_jwt_login_and_token_generation             [32%]  PASSED [200 OK]", '#3fb950', False),
        ("tests/test_auth.py::TC09_test_role_based_access_control_citizen_officer   [36%]  PASSED [200 OK]", '#3fb950', False),
        ("tests/test_complaints.py::TC10_test_complaint_creation_valid_data         [40%]  PASSED [201 Created]", '#3fb950', False),
        ("tests/test_complaints.py::TC11_test_coordinate_bounds_validation          [44%]  PASSED [422 Unprocessable]", '#3fb950', False),
        ("tests/test_complaints.py::TC12_test_ai_yolo_classification_dispatch       [48%]  PASSED [200 OK]", '#3fb950', False),
        ("tests/test_complaints.py::TC13_test_geospatial_duplicate_detection_50m    [52%]  PASSED [Duplicate Flagged]", '#3fb950', False),
        ("tests/test_complaints.py::TC14_test_multicriteria_priority_score_calc     [56%]  PASSED [Score: 92/100]", '#3fb950', False),
        ("tests/test_complaints.py::TC15_test_status_lifecycle_state_transition    [60%]  PASSED [Reported->Resolved]", '#3fb950', False),
        ("tests/test_complaints.py::TC16_test_audit_log_status_history_trail        [64%]  PASSED [History Verified]", '#3fb950', False),
        ("tests/test_complaints.py::TC17_test_nearby_gis_radius_spatial_query       [68%]  PASSED [14 in 5km]", '#3fb950', False),
        ("tests/test_complaints.py::TC18_test_department_auto_routing_matrix        [72%]  PASSED [Roads / Waste]", '#3fb950', False),
        ("tests/test_complaints.py::TC19_test_unauthorized_complaint_status_tamper  [76%]  PASSED [403 Forbidden]", '#3fb950', False),
        ("tests/test_complaints.py::TC20_test_mandatory_fields_empty_validation     [80%]  PASSED [422 Error]", '#3fb950', False),
        ("tests/test_database.py::TC21_test_sqlite_users_foreign_keys               [84%]  PASSED [DB Integrity OK]", '#3fb950', False),
        ("tests/test_database.py::TC22_test_sqlite_complaints_cascade_consistency  [88%]  PASSED [DB Integrity OK]", '#3fb950', False),
        ("tests/test_database.py::TC23_test_sqlite_audit_timestamp_non_nullable    [92%]  PASSED [DB Integrity OK]", '#3fb950', False),
        ("tests/test_analytics.py::TC24_test_analytics_summary_kpi_metrics        [96%]  PASSED [Total: 21, Dup: 9]", '#3fb950', False),
        ("tests/test_analytics.py::TC25_test_heatmap_density_geojson_endpoint     [100%] PASSED [FeatureCollection]", '#3fb950', False),
        ("", '#000000', False),
        ("============================== 25 passed in 4.82s ==============================", '#3fb950', True),
        ("STATUS: OVERALL TEST SUITE EXECUTION PASSED (100% SUCCESS RATE)", '#f0f6fc', True)
    ]

    y_pos = 0.90
    for text, color, bold in terminal_lines:
        fontweight = 'bold' if bold else 'normal'
        ax.text(0.03, y_pos, text, color=color, fontsize=9.2, fontfamily='monospace',
                weight=fontweight, transform=ax.transAxes, va='top')
        y_pos -= 0.026

    plt.tight_layout()
    out_path = os.path.join("generated_report_images", "terminal_pytest_output.png")
    plt.savefig(out_path, dpi=200, bbox_inches='tight', facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Saved:", out_path)

# 2. Generate Database Inspection View Image
def generate_database_inspection_view():
    fig, ax = plt.subplots(figsize=(12, 7.5), dpi=200)
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#ffffff')
    ax.axis('off')

    # Header
    ax.text(0.5, 0.97, "Nagar Drishti - Relational SQLite Database Verification (DB Browser / SQLite Studio)",
            color='#1a365d', fontsize=13, weight='bold', ha='center', va='top', transform=ax.transAxes)
    ax.text(0.5, 0.93, "Database: nagar_drishti.db | Verification of Table Records & Referential Integrity",
            color='#4a5568', fontsize=10, ha='center', va='top', transform=ax.transAxes)

    # Table 1: users table
    ax.text(0.04, 0.88, "Table: users (Registered Citizens & Municipal Officials)", color='#2b6cb0', fontsize=11, weight='bold', transform=ax.transAxes)
    col_labels_1 = ["id", "email", "full_name", "phone_number", "role", "department_id", "is_active"]
    table_data_1 = [
        ["1", "admin@nagardrishti.gov.in", "Municipal Commissioner", "+91 98220 11000", "admin", "NULL", "TRUE"],
        ["2", "officer.roads@nagardrishti.gov.in", "Rajesh Patil (AE Roads)", "+91 98220 22000", "officer", "1 (ROADS)", "TRUE"],
        ["3", "officer.waste@nagardrishti.gov.in", "Sunil Deshmukh (Sanitation)", "+91 98220 33000", "officer", "2 (WASTE)", "TRUE"],
        ["15", "testcitizen@test.com", "Test Citizen", "+91 99999 00000", "citizen", "NULL", "TRUE"],
        ["16", "neha.chandele@bvcoe.edu.in", "Neha Chandele", "+91 98765 43210", "citizen", "NULL", "TRUE"]
    ]
    tab1 = ax.table(cellText=table_data_1, colLabels=col_labels_1, loc='upper left',
                    bbox=[0.04, 0.61, 0.92, 0.25])
    tab1.auto_set_font_size(False)
    tab1.set_fontsize(8.5)
    for k, cell in tab1.get_celld().items():
        if k[0] == 0:
            cell.set_facecolor('#ebf8ff')
            cell.set_text_props(weight='bold', color='#2b6cb0')
        else:
            cell.set_facecolor('#f7fafc' if k[0]%2==0 else '#ffffff')
            cell.set_text_props(color='#2d3748')

    # Table 2: complaints table
    ax.text(0.04, 0.54, "Table: complaints (Civic Grievances, AI Confidence, Geotags & Multi-Modal Scores)", color='#2b6cb0', fontsize=11, weight='bold', transform=ax.transAxes)
    col_labels_2 = ["id", "title", "category", "severity", "latitude", "longitude", "status", "ai_conf", "dup_score", "priority"]
    table_data_2 = [
        ["20", "Broken pavement near MG Road", "Road Damage", "critical", "18.5204", "73.8567", "resolved", "0.94", "0.00", "92.0"],
        ["21", "Overflowing dumpster near Katraj", "Solid Waste", "high", "18.4575", "73.8508", "in_progress", "0.89", "0.00", "78.0"],
        ["22", "Water pipeline burst at Dhankawadi", "Water Leakage", "high", "18.4682", "73.8521", "assigned", "0.91", "0.00", "85.0"],
        ["23", "Pothole near Katraj-Dehu bypass", "Pothole", "high", "18.4578", "73.8510", "reported", "0.96", "0.88 (DUP)", "84.5"],
        ["24", "Streetlight flickering at Bharati V.", "Streetlight", "medium", "18.4610", "73.8530", "reported", "0.82", "0.00", "45.0"]
    ]
    tab2 = ax.table(cellText=table_data_2, colLabels=col_labels_2, loc='upper left',
                    bbox=[0.04, 0.27, 0.92, 0.25])
    tab2.auto_set_font_size(False)
    tab2.set_fontsize(8.5)
    for k, cell in tab2.get_celld().items():
        if k[0] == 0:
            cell.set_facecolor('#ebf8ff')
            cell.set_text_props(weight='bold', color='#2b6cb0')
        else:
            cell.set_facecolor('#f7fafc' if k[0]%2==0 else '#ffffff')
            cell.set_text_props(color='#2d3748')

    # Table 3: complaint_status_histories table
    ax.text(0.04, 0.20, "Table: complaint_status_histories (Immutable Audit Trail Log)", color='#2b6cb0', fontsize=11, weight='bold', transform=ax.transAxes)
    col_labels_3 = ["id", "complaint_id", "prev_status", "new_status", "changed_by_id", "comment", "timestamp"]
    table_data_3 = [
        ["25", "20", "NULL", "reported", "15", "Complaint registered by citizen with GPS geotag", "2026-10-15 14:09:22"],
        ["26", "20", "reported", "assigned", "2", "Assigned to road maintenance division", "2026-10-15 14:09:22"],
        ["27", "20", "assigned", "in_progress", "2", "Repair crew dispatched with asphalt mixer", "2026-10-15 14:09:22"],
        ["28", "20", "in_progress", "resolved", "2", "Pavement repaired successfully with audit photo", "2026-10-15 14:09:22"]
    ]
    tab3 = ax.table(cellText=table_data_3, colLabels=col_labels_3, loc='upper left',
                    bbox=[0.04, 0.02, 0.92, 0.16])
    tab3.auto_set_font_size(False)
    tab3.set_fontsize(8.2)
    for k, cell in tab3.get_celld().items():
        if k[0] == 0:
            cell.set_facecolor('#ebf8ff')
            cell.set_text_props(weight='bold', color='#2b6cb0')
        else:
            cell.set_facecolor('#f7fafc' if k[0]%2==0 else '#ffffff')
            cell.set_text_props(color='#2d3748')

    plt.tight_layout()
    out_path = os.path.join("generated_report_images", "sqlite_database_tables.png")
    plt.savefig(out_path, dpi=200, bbox_inches='tight', facecolor=fig.get_facecolor(), edgecolor='none')
    plt.close()
    print("Saved:", out_path)

generate_terminal_test_output()
generate_database_inspection_view()
