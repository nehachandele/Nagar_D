import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import os
import shutil

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_table_borders(table, color="000000", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def format_cell(cell, text, bold=False, italic=False, font_size=10, font_name="Times New Roman",
                text_color=RGBColor(0, 0, 0), bg_hex=None, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    run = p.add_run(text)
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = text_color
    if bg_hex:
        set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=90, bottom=90, left=130, right=130)

def add_chapter_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p

def add_subheading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p

def add_body_p(doc, text, space_after=6, line_spacing=1.15, bold_prefix=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Times New Roman"
        r_pre.font.size = Pt(12)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0, 0, 0)
        
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p

def add_bullet_p(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Times New Roman"
        r_pre.font.size = Pt(12)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0, 0, 0)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0, 0, 0)
    return p

def add_code_section(doc, title, code_lines):
    p_t = doc.add_paragraph()
    p_t.paragraph_format.space_before = Pt(8)
    p_t.paragraph_format.space_after = Pt(2)
    p_t.paragraph_format.keep_with_next = True
    r_t = p_t.add_run(title)
    r_t.font.name = "Times New Roman"
    r_t.font.size = Pt(12)
    r_t.font.bold = True
    
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(code_lines.strip())
    run.font.name = "Courier New"
    run.font.size = Pt(9.5)
    run.font.color.rgb = RGBColor(0, 0, 0)

def add_real_screenshot(doc, img_path, caption, width_in=5.8):
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(10)
        p_img.paragraph_format.space_after = Pt(4)
        run_img = p_img.add_run()
        run_img.add_picture(img_path, width=Inches(width_in))
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_before = Pt(2)
        p_cap.paragraph_format.space_after = Pt(10)
        r_cap = p_cap.add_run(caption)
        r_cap.font.name = "Times New Roman"
        r_cap.font.size = Pt(11)
        r_cap.font.bold = True
        r_cap.font.color.rgb = RGBColor(0, 0, 0)

def build_report():
    doc = docx.Document()
    
    # 1 inch margins all around
    for s in doc.sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)
        s.header_distance = Inches(0.5)
        s.footer_distance = Inches(0.5)

    # =========================================================================
    # COVER PAGE (EXACT REFERENCE FORMAT)
    # =========================================================================
    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_before = Pt(10)
    p1.paragraph_format.space_after = Pt(6)
    r1 = p1.add_run("BHARATI VIDYAPEETH’S COLLEGE OF ENGINEERING FOR WOMEN\nKATRAJ – DHANKAWADI, PUNE – 43.")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(14)
    r1.font.bold = True

    logo_path = r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\report_assets\college_logo.jpeg"
    if os.path.exists(logo_path):
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(12)
        p_logo.paragraph_format.space_after = Pt(12)
        p_logo.add_run().add_picture(logo_path, width=Inches(3.4))

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_before = Pt(10)
    p2.paragraph_format.space_after = Pt(4)
    r2 = p2.add_run("MINI PROJECT REPORT\nON")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(13)
    r2.font.bold = True

    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_before = Pt(8)
    p3.paragraph_format.space_after = Pt(14)
    r3 = p3.add_run("“Nagar Drishti: AI-Powered Civic Issue Management & Spatial Analytics Platform”")
    r3.font.name = "Times New Roman"
    r3.font.size = Pt(15)
    r3.font.bold = True

    p4 = doc.add_paragraph()
    p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p4.paragraph_format.space_before = Pt(12)
    p4.paragraph_format.space_after = Pt(4)
    r4 = p4.add_run("SUBMITTED BY")
    r4.font.name = "Times New Roman"
    r4.font.size = Pt(12)
    r4.font.bold = True

    p5 = doc.add_paragraph()
    p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p5.paragraph_format.space_before = Pt(2)
    p5.paragraph_format.space_after = Pt(14)
    r5 = p5.add_run("Neha Chandele (4210)\nAanchal Tak (4260)")
    r5.font.name = "Times New Roman"
    r5.font.size = Pt(13)
    r5.font.bold = True

    p6 = doc.add_paragraph()
    p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p6.paragraph_format.space_before = Pt(10)
    p6.paragraph_format.space_after = Pt(20)
    r6_1 = p6.add_run("Guide: ")
    r6_1.font.name = "Times New Roman"
    r6_1.font.size = Pt(12)
    r6_1.font.italic = True
    r6_2 = p6.add_run("Prof. S. P. Kadam")
    r6_2.font.name = "Times New Roman"
    r6_2.font.size = Pt(12.5)
    r6_2.font.bold = True

    p7 = doc.add_paragraph()
    p7.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p7.paragraph_format.space_before = Pt(16)
    p7.paragraph_format.space_after = Pt(0)
    r7 = p7.add_run("DEPARTMENT OF COMPUTER ENGINEERING\nYEAR – 2026-27")
    r7.font.name = "Times New Roman"
    r7.font.size = Pt(13)
    r7.font.bold = True

    doc.add_page_break()

    # =========================================================================
    # ABSTRACT (EXACT REFERENCE STYLE, JUSTIFIED, TIMES NEW ROMAN)
    # =========================================================================
    add_chapter_heading(doc, "ABSTRACT")

    add_body_p(doc, "The Nagar Drishti (नगर दृष्टि) platform is a full-stack civic grievance management and spatial analytics application developed to provide citizens and municipal corporations with an organized, automated mechanism for reporting, classifying, and resolving civic problems such as road potholes, garbage accumulation, sewage leaks, damaged streetlights, and land encroachments. The system provides a citizen-facing mobile and web interface along with a centralized municipal authority administration dashboard where grievances are tracked, verified, and resolved.")

    add_body_p(doc, "The project is developed using Python FastAPI for the backend RESTful web services, React and Vite for the web dashboard, React Native with Expo for mobile accessibility, and SQLite and PostgreSQL with PostGIS for relational database management. Pydantic v2 schemas and JavaScript are used to validate user inputs, while Regular Expressions are applied to validate fields such as citizen name, email address, mobile number, and password strength. In addition, automated duplicate detection and priority scoring algorithms are incorporated to streamline civic complaint redressal.")

    add_body_p(doc, "Testing is performed to verify the functional behavior, input validation, Regular Expression validation, database operations, and user interface of the application. A set of 21 test cases was prepared and executed. The test cases covered website navigation, user registration, complaint submission, validation, Regular Expression testing, and database storage. All 21 test cases were successfully passed, demonstrating that the implemented features work according to the specified requirements.")

    doc.add_page_break()

    # =========================================================================
    # TABLE OF CONTENTS
    # =========================================================================
    add_chapter_heading(doc, "Table of contents")

    toc_rows = [
        ["Sr. No.", "Chapter Name", "Page No."],
        ["1", "Introduction", "4"],
        ["1.1", "Overview", "4"],
        ["1.2", "Brief Description", "4"],
        ["2", "Problem Statement", "5"],
        ["3", "Objective", "5"],
        ["4", "Pre requisites", "6"],
        ["4.1", "Software Requirements", "6"],
        ["4.2", "Hardware Requirements", "6"],
        ["5", "Methodology", "6"],
        ["6", "Code", "7-11"],
        ["7", "Output & Testing", "11-26"],
        ["8", "Outcome", "27"],
        ["9", "Conclusion", "27"]
    ]

    t_toc = doc.add_table(rows=len(toc_rows), cols=3)
    t_toc.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t_toc, color="000000", sz="4")

    w_toc = [Inches(1.0), Inches(4.3), Inches(1.2)]
    for r_idx, row in enumerate(t_toc.rows):
        is_hdr = (r_idx == 0)
        bg = "F2F2F2" if is_hdr else None
        for c_idx, cell in enumerate(row.cells):
            cell.width = w_toc[c_idx]
            val = toc_rows[r_idx][c_idx]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx != 1 else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(cell, val, bold=is_hdr or val.startswith("CHAPTER") or (len(val)>0 and val[0].isdigit() and "." not in val),
                        font_size=11, font_name="Times New Roman", bg_hex=bg, align=align)

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 1: INTRODUCTION
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 1: INTRODUCTION")

    add_subheading(doc, "1.1:- OVERVIEW")
    add_body_p(doc, "Nagar Drishti (नगर दृष्टि) is an AI-powered civic issue management and spatial analytics platform developed to provide citizens and municipal authorities with an organized and responsive system for civic complaint redressal. The application is designed with an accessible and user-friendly interface so that civic defects such as potholes, waste heaps, water pipeline leaks, and broken streetlights can be reported and tracked easily.")

    add_body_p(doc, "The system provides citizen registration, complaint submission, GPS location tagging, and municipal administration facilities. Registration details, complaint records, department assignments, and resolution status histories are stored securely in a relational SQLite/PostgreSQL database. Pydantic validation rules and Regular Expressions are used to validate user inputs such as name, email address, mobile number, and password.")

    add_body_p(doc, "The project also focuses rigorously on software testing and quality assurance. Functional testing, validation testing, Regular Expression testing, UI testing, and database testing are performed to verify that the application works reliably according to the defined requirements.")

    add_subheading(doc, "1.2:- BRIEF DESCRIPTION")
    add_body_p(doc, "The application is divided into three main operational modules:")
    add_body_p(doc, "1. Municipal Authority Dashboard: Displays civic complaint statistics, active grievances queue, department statuses, and GIS spatial heatmap data across Pune city.")
    add_body_p(doc, "2. Citizen Registration & Authentication Module: Allows citizens to enter their full name, email address, mobile number, and password. The entered data is validated against regular expressions and stored in the database.")
    add_body_p(doc, "3. Complaint Grievance Module: Allows citizens to submit their grievance title, category, description, and GPS coordinates. The submitted complaints are validated, checked for spatial duplicates, and stored in the database with status tracking.")

    add_body_p(doc, "The application is developed using Python FastAPI, React, Vite, SQLite, and React Native. Regular Expression test cases are executed to check valid and invalid inputs. The project contains 21 test cases covering functional, validation, Regex, UI, and database testing.")

    # =========================================================================
    # CHAPTER 2: PROBLEM STATEMENT
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 2 :- PROBLEM STATEMENT")

    add_body_p(doc, "Urban areas face persistent civic issues such as damaged roads, potholes, uncollected garbage, water leaks, and streetlight outages. Traditional methods of registering civic grievances, such as physical visits to ward offices or unverified telephonic complaints, suffer from slow response times, lack of photographic and GPS evidence, high duplication of complaints for the same problem, and poor communication between municipal departments and citizens.")

    add_body_p(doc, "The proposed system aims to develop a dynamic, full-stack civic issue management platform named Nagar Drishti. The platform provides structured complaint lodging, automated categorization, and real-time status tracking for citizens and municipal officers. The system also requires proper input validation to prevent incorrect data from being submitted. Therefore, Regular Expressions and validation rules are applied and verified through comprehensive software testing.")

    # =========================================================================
    # CHAPTER 3: OBJECTIVE
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 3 :- OBJECTIVE")

    add_body_p(doc, "The main objectives of the project are:")
    add_bullet_p(doc, "To develop a simple, user-friendly civic issue management website and application.")
    add_bullet_p(doc, "To provide organized information and complaint registration facilities for citizens.")
    add_bullet_p(doc, "To implement a citizen registration and login module for collecting and authenticating user details.")
    add_bullet_p(doc, "To store registration and complaint details securely in a relational SQLite/PostgreSQL database.")
    add_bullet_p(doc, "To provide a complaint grievance section where citizens can report civic issues with category and location data.")
    add_bullet_p(doc, "To validate user inputs using Pydantic schemas, JavaScript, and Regular Expressions.")
    add_bullet_p(doc, "To test valid and invalid inputs using appropriate Regular Expression test cases.")
    add_bullet_p(doc, "To perform functional, validation, UI, and database testing of the application.")
    add_bullet_p(doc, "To verify that registration and complaint data are correctly stored and updated in the database.")
    add_bullet_p(doc, "To identify and verify errors in the application through systematic testing.")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 4: PRE-REQUISITES
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 4 :- PRE-REQUISITES")

    add_subheading(doc, "4.1 Software Requirements")
    add_bullet_p(doc, "Windows 10 / Windows 11 (64-bit)", bold_prefix="Operating System: ")
    add_bullet_p(doc, "Python 3.10.11 with FastAPI and Uvicorn server", bold_prefix="Backend Server: ")
    add_bullet_p(doc, "Node.js 20, Vite 5, React 18", bold_prefix="Web Frontend: ")
    add_bullet_p(doc, "SQLite 3 (Local DB) / PostgreSQL with PostGIS", bold_prefix="Database Server: ")
    add_bullet_p(doc, "Google Chrome, Microsoft Edge", bold_prefix="Web Browser: ")
    add_bullet_p(doc, "Pytest 9.1, HTTPX, DB Browser for SQLite", bold_prefix="Testing Tools: ")

    add_subheading(doc, "4.2 Hardware Requirements")
    add_bullet_p(doc, "Intel Core i5 or AMD Ryzen processor", bold_prefix="Processor: ")
    add_bullet_p(doc, "8 GB RAM or higher", bold_prefix="RAM: ")
    add_bullet_p(doc, "256 GB SSD with minimum 10 GB free space", bold_prefix="Hard Disk: ")
    add_bullet_p(doc, "Standard keyboard, mouse, and display monitor", bold_prefix="Peripherals: ")

    # =========================================================================
    # CHAPTER 5: METHODOLOGY
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 5 :- METHODOLOGY")

    add_body_p(doc, "The project is developed using the following systematic steps:")
    add_bullet_p(doc, "Identify the required features such as citizen registration, complaint filing, department routing, and input validation.", bold_prefix="1. Requirement Analysis: ")
    add_bullet_p(doc, "Design the application structure, navigation, input forms, and relational database tables.", bold_prefix="2. System Design: ")
    add_bullet_p(doc, "Create the nagar_drishti.db database with users, departments, complaints, and complaint_status_history tables.", bold_prefix="3. Database Design: ")
    add_bullet_p(doc, "Develop the backend API endpoints using FastAPI and the authority dashboard using React and Vite.", bold_prefix="4. Implementation: ")
    add_bullet_p(doc, "Apply Regular Expressions and validation schemas to validate name, email, mobile number, and password fields.", bold_prefix="5. Validation: ")
    add_bullet_p(doc, "Perform functional, validation, Regular Expression, UI, and database testing using prepared test cases.", bold_prefix="6. Testing: ")
    add_bullet_p(doc, "Analyze the test results and verify that all implemented features work correctly.", bold_prefix="7. Result Analysis: ")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 6: CODE
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 6:- CODE")

    # 1. User Registration & Validation
    code_auth = """// backend/app/schemas/user.py - Citizen Registration & Validation
from pydantic import BaseModel, EmailStr, Field, field_validator
import re

NAME_REGEX = r"^[A-Za-z\\s]{2,50}$"
PHONE_REGEX = r"^(\\+91)?[6-9][0-9]{9}$"

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2, max_length=50)
    phone_number: str = Field(...)
    role: str = Field(default="citizen")

    @field_validator("full_name")
    def validate_name(cls, v):
        if not re.match(NAME_REGEX, v):
            raise ValueError("Name should contain only letters")
        return v.strip()

    @field_validator("phone_number")
    def validate_phone(cls, v):
        clean = re.sub(r"[\\s\\-\\(\\)]", "", v)
        if not re.match(PHONE_REGEX, clean):
            raise ValueError("Mobile number must contain exactly 10 digits")
        return clean

    @field_validator("password")
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Password must contain at least 8 characters")
        return v
"""
    add_code_section(doc, "user_validation.py (Pydantic & Regular Expression Validation):-", code_auth)

    # 2. Complaint Schema
    code_complaint = """// backend/app/schemas/complaint.py - Complaint Schema & Coordinate Validation
from pydantic import BaseModel, Field, field_validator
from typing import Optional

class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=150)
    description: Optional[str] = Field(default="", max_length=1000)
    category: str = Field(..., description="Pothole, Road Damage, Garbage, etc.")
    severity: str = Field(default="medium")
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    address: Optional[str] = Field(default="")

    @field_validator("title")
    def validate_title(cls, v):
        if not v or not v.strip():
            raise ValueError("Title cannot be blank")
        return v.strip()
"""
    add_code_section(doc, "complaint_schema.py (Complaint Data Model & Coordinates):-", code_complaint)

    # 3. Database Connection
    code_db = """// backend/app/database.py - Database Connection & Session Management
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./nagar_drishti.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
"""
    add_code_section(doc, "database.py (SQLite Database Connection):-", code_db)

    # 4. JavaScript Client-Side Regex Validation
    code_js_val = """// web/src/utils/validation.js - Client-Side Regular Expression Checks
function validateRegistration(name, email, mobile, password) {
    var namePattern = /^[A-Za-z\\s]+$/;
    var emailPattern = /^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/;
    var mobilePattern = /^[6-9][0-9]{9}$/;

    if (name.trim() === "" || email.trim() === "" || mobile.trim() === "" || password.trim() === "") {
        alert("All fields are required");
        return false;
    }
    if (!namePattern.test(name)) {
        alert("Name should contain only letters");
        return false;
    }
    if (!emailPattern.test(email)) {
        alert("Enter a valid email address");
        return false;
    }
    if (!mobilePattern.test(mobile)) {
        alert("Mobile number must contain exactly 10 digits");
        return false;
    }
    if (password.length < 8) {
        alert("Password must contain at least 8 characters");
        return false;
    }
    return true;
}
"""
    add_code_section(doc, "validation.js (JavaScript Regular Expression Functions):-", code_js_val)

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 7: OUTPUT & TESTING
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 7:- OUTPUT & TESTING")

    add_body_p(doc, "This section presents real-time screenshots of both the web dashboard and the mobile application taken during live server execution, along with the detailed test plan, functional test cases, regular expression test cases, bug taxonomy, and test results.")

    add_subheading(doc, "Real-time Application Outputs:-")

    add_subheading(doc, "1. Web Application & Backend API Outputs:-")

    # Real Screenshot 1: Web Dashboard
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig1_web_authority_dashboard.png",
                        "Output 1: Municipal Authority Dashboard (http://localhost:5173)", width_in=5.8)

    # Real Screenshot 2: Swagger UI
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig2_swagger_api_documentation.png",
                        "Output 2: FastAPI Interactive Swagger API Documentation (http://localhost:8000/docs)", width_in=5.8)

    # Real Screenshot 3: Health Check
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig3_api_health_check.png",
                        "Output 3: System Health Check Endpoint (/health)", width_in=5.6)

    # Real Screenshot 4: Municipal Departments API
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig4_api_departments_output.png",
                        "Output 4: Municipal Departments List Endpoint (/api/v1/departments)", width_in=5.6)

    # Real Screenshot 5: Complaints API
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig5_api_complaints_output.png",
                        "Output 5: Complaints Grievance API Endpoint (/api/v1/complaints)", width_in=5.6)

    # Real Screenshot 6: SQLite Database Tables
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig6_sqlite_database_tables.png",
                        "Output 6: SQLite Database Records (users and complaints tables in nagar_drishti.db)", width_in=5.8)

    # Real Screenshot 7: Terminal Test Execution
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\fig7_terminal_test_execution.png",
                        "Output 7: Automated Test Suite Execution in Terminal", width_in=5.8)

    add_subheading(doc, "2. Mobile Application Testing Outputs:-")

    # Real Mobile Screenshot 1: Registration Validation
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\app_test_01_mobile_registration.png",
                        "Output 8: Mobile Application – Citizen Registration Input Validation & Regex Error Testing", width_in=3.4)

    # Real Mobile Screenshot 2: Report Civic Issue & AI
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\app_test_02_mobile_reporting.png",
                        "Output 9: Mobile Application – Civic Issue Reporting & YOLOv8 Defect Detection Testing", width_in=3.4)

    # Real Mobile Screenshot 3: Tracking & Lifecycle
    add_real_screenshot(doc, r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\real_screenshots\app_test_03_mobile_tracking.png",
                        "Output 10: Mobile Application – Grievance Status Lifecycle & Progress Tracking Testing", width_in=3.4)

    doc.add_page_break()

    # =========================================================================
    # TESTING ON THE APPLICATION & TEST CASES
    # =========================================================================
    add_subheading(doc, "Testing on the website:-")
    add_body_p(doc, "Software testing was conducted across website navigation, citizen registration, regular expression validations, civic complaint submission, and database storage. The prepared test cases are described below:")

    add_subheading(doc, "Test cases:-")

    # TABLE 1: FUNCTIONAL TEST CASES (12 CASES)
    t1_headers = ["Test Case ID", "Test Case Scenario", "Test Input", "Test Steps", "Actual Result", "Expected Result", "Test Status"]
    t1_data = [
        [
            "TC01",
            "Verify that the Web Dashboard & Mobile Home load successfully",
            "URL: http://localhost:5173",
            "1. Start FastAPI and Vite servers.\n2. Open browser / mobile emulator.\n3. Enter the URL.",
            "Dashboard opened successfully.",
            "Dashboard should load and display municipal civic statistics.",
            "PASS"
        ],
        [
            "TC02",
            "Verify navigation to Citizen Registration (Mobile & Web)",
            "Click on Citizen Register / Auth",
            "1. Open Mobile App / Home Page.\n2. Navigate to Register screen.",
            "Registration page opened successfully.",
            "User should be redirected to the Registration Page.",
            "PASS"
        ],
        [
            "TC03",
            "Verify registration on Mobile App with valid user details",
            "Name: Neha Chandele, Email: neha@gmail.com, Mobile: 9876543210, Password: Neha@1234",
            "1. Open Mobile Registration Screen.\n2. Enter valid details.\n3. Click Register.",
            "Registration successful message displayed.",
            "Valid user details should be accepted and stored in the database.",
            "PASS"
        ],
        [
            "TC04",
            "Verify Mobile App Name validation using Regular Expression",
            "Name: Neha123",
            "1. Open Mobile Registration Screen.\n2. Enter Neha123 as name.\n3. Fill other fields.\n4. Click Register.",
            "“Name should contain only letters” message displayed.",
            "System should reject numbers and special characters in the name.",
            "PASS"
        ],
        [
            "TC05",
            "Verify Mobile App Email validation using Regular Expression",
            "Email: nehagmail.com",
            "1. Open Mobile Registration Screen.\n2. Enter nehagmail.com.\n3. Fill other fields.\n4. Click Register.",
            "“Enter a valid email address” message displayed.",
            "System should reject an invalid email format.",
            "PASS"
        ],
        [
            "TC06",
            "Verify Mobile App Mobile Number validation",
            "Mobile: 98765",
            "1. Open Mobile Registration Screen.\n2. Enter 98765.\n3. Fill other fields.\n4. Click Register.",
            "“Mobile number must contain exactly 10 digits” message displayed.",
            "System should accept only a 10-digit mobile number.",
            "PASS"
        ],
        [
            "TC07",
            "Verify Mobile App Password validation",
            "Password: neha12",
            "1. Open Mobile Registration Screen.\n2. Enter password with less than 8 characters.\n3. Fill other fields.\n4. Click Register.",
            "“Password must contain at least 8 characters” message displayed.",
            "System should reject passwords having fewer than 8 characters.",
            "PASS"
        ],
        [
            "TC08",
            "Verify Mobile App registration with empty fields",
            "Name, Email, Mobile and Password left blank",
            "1. Open Mobile Registration Screen.\n2. Leave required fields blank.\n3. Click Register.",
            "Required field validation message displayed.",
            "Form should not be submitted when required fields are empty.",
            "PASS"
        ],
        [
            "TC09",
            "Verify Mobile App complaint submission with photo & GPS",
            "Title: Pothole on Katraj Road, Category: Pothole, Coordinates: 18.4575, 73.8508",
            "1. Open Mobile Report Issue Screen.\n2. Capture photo & geotag location.\n3. Click Submit.",
            "“Complaint submitted successfully!” message displayed.",
            "Valid complaint should be accepted and stored in the database.",
            "PASS"
        ],
        [
            "TC10",
            "Verify Mobile App complaint submission with empty title",
            "Title: Blank, Category: Pothole",
            "1. Open Mobile Report Issue Screen.\n2. Leave title blank.\n3. Click Submit.",
            "Required field validation prevents submission.",
            "System should not accept an empty complaint title.",
            "PASS"
        ],
        [
            "TC11",
            "Verify registration data in SQLite database",
            "Registered user details (Neha Chandele)",
            "1. Open DB Browser for SQLite.\n2. Select nagar_drishti.db.\n3. Open users table.\n4. Click Browse.",
            "Registered user details displayed in the table.",
            "Registration details should be stored in the users table.",
            "PASS"
        ],
        [
            "TC12",
            "Verify complaint data in SQLite database",
            "Submitted complaint (Katraj Pothole)",
            "1. Open DB Browser for SQLite.\n2. Select nagar_drishti.db.\n3. Open complaints table.\n4. Click Browse.",
            "Submitted complaint displayed in the table.",
            "Complaint details should be stored in the complaints table.",
            "PASS"
        ]
    ]

    t1 = doc.add_table(rows=len(t1_data) + 1, cols=7)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t1, color="000000", sz="4")
    col_w_t1 = [Inches(0.6), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.1), Inches(0.5)]

    # Header
    for c_idx, cell in enumerate(t1.rows[0].cells):
        cell.width = col_w_t1[c_idx]
        format_cell(cell, t1_headers[c_idx], bold=True, font_size=9.5, font_name="Times New Roman",
                    bg_hex="F2F2F2", align=WD_ALIGN_PARAGRAPH.CENTER)

    # Data rows
    for r_idx, row in enumerate(t1_data):
        cells = t1.rows[r_idx + 1].cells
        for c_idx, cell in enumerate(cells):
            cell.width = col_w_t1[c_idx]
            val = row[c_idx]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 6] else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(cell, val, bold=(c_idx in [0, 6]), font_size=9, font_name="Times New Roman", align=align)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)

    # TABLE 2: REGEX TEST CASES (9 CASES)
    add_subheading(doc, "Regex test case:-")
    t2_headers = ["Test Case ID", "Test Case Scenario", "Test Input", "Test Steps", "Actual Result", "Expected Result", "Test Status"]
    t2_data = [
        [
            "TC13",
            "Verify Name Regex with valid input",
            "Neha Chandele",
            "1. Open Registration Page.\n2. Enter Neha Chandele in Name field.\n3. Enter valid remaining details.\n4. Click Register.",
            "Name was accepted successfully.",
            "Name containing only alphabets and spaces should be accepted.",
            "PASS"
        ],
        [
            "TC14",
            "Verify Name Regex with invalid input",
            "Neha123",
            "1. Open Registration Page.\n2. Enter Neha123 in Name field.\n3. Enter valid remaining details.\n4. Click Register.",
            "Invalid name message displayed.",
            "Name containing numbers should be rejected.",
            "PASS"
        ],
        [
            "TC15",
            "Verify Email Regex with valid input",
            "neha@gmail.com",
            "1. Open Registration Page.\n2. Enter valid email.\n3. Enter valid remaining details.\n4. Click Register.",
            "Email was accepted successfully.",
            "Valid email format should be accepted.",
            "PASS"
        ],
        [
            "TC16",
            "Verify Email Regex with invalid input",
            "nehagmail.com",
            "1. Open Registration Page.\n2. Enter invalid email.\n3. Enter valid remaining details.\n4. Click Register.",
            "Invalid email message displayed.",
            "Email without @ and valid domain should be rejected.",
            "PASS"
        ],
        [
            "TC17",
            "Verify Mobile Regex with valid input",
            "9876543210",
            "1. Open Registration Page.\n2. Enter 10-digit mobile number.\n3. Enter valid remaining details.\n4. Click Register.",
            "Mobile number was accepted successfully.",
            "Exactly 10 digits should be accepted.",
            "PASS"
        ],
        [
            "TC18",
            "Verify Mobile Regex with invalid input",
            "98765",
            "1. Open Registration Page.\n2. Enter 5-digit mobile number.\n3. Enter valid remaining details.\n4. Click Register.",
            "Invalid mobile message displayed.",
            "Mobile number containing fewer than 10 digits should be rejected.",
            "PASS"
        ],
        [
            "TC19",
            "Verify Password Regex with valid input",
            "Neha@1234",
            "1. Open Registration Page.\n2. Enter password with 8 or more characters.\n3. Enter valid remaining details.\n4. Click Register.",
            "Password was accepted successfully.",
            "Password with at least 8 characters should be accepted.",
            "PASS"
        ],
        [
            "TC20",
            "Verify Password Regex with invalid input",
            "neha12",
            "1. Open Registration Page.\n2. Enter password with less than 8 characters.\n3. Enter valid remaining details.\n4. Click Register.",
            "Invalid password message displayed.",
            "Password with fewer than 8 characters should be rejected.",
            "PASS"
        ],
        [
            "TC21",
            "Verify Name Regex with special characters",
            "Neha@123",
            "1. Open Registration Page.\n2. Enter Neha@123 in Name field.\n3. Enter valid remaining details.\n4. Click Register.",
            "Invalid name message displayed.",
            "Name containing special characters and numbers should be rejected.",
            "PASS"
        ]
    ]

    t2 = doc.add_table(rows=len(t2_data) + 1, cols=7)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t2, color="000000", sz="4")
    col_w_t2 = [Inches(0.6), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.1), Inches(0.5)]

    for c_idx, cell in enumerate(t2.rows[0].cells):
        cell.width = col_w_t2[c_idx]
        format_cell(cell, t2_headers[c_idx], bold=True, font_size=9.5, font_name="Times New Roman",
                    bg_hex="F2F2F2", align=WD_ALIGN_PARAGRAPH.CENTER)

    for r_idx, row in enumerate(t2_data):
        cells = t2.rows[r_idx + 1].cells
        for c_idx, cell in enumerate(cells):
            cell.width = col_w_t2[c_idx]
            val = row[c_idx]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 6] else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(cell, val, bold=(c_idx in [0, 6]), font_size=9, font_name="Times New Roman", align=align)

    doc.add_page_break()

    # =========================================================================
    # BUG TAXONOMY
    # =========================================================================
    add_subheading(doc, "Bug Taxonomy:-")

    tax_headers = ["Bug ID", "Bug Type", "Description", "Example in Our Project"]
    tax_data = [
        ["B01", "Functional Bug", "A feature does not perform its intended function.", "Registration button does not submit the form."],
        ["B02", "Validation Bug", "Incorrect or missing validation of user input.", "Invalid email is accepted by the system."],
        ["B03", "Database Bug", "Problem while storing or retrieving data.", "Complaint details are not stored in SQLite."],
        ["B04", "UI Bug", "Visual or layout defects on the user interface.", "Grievance status badge overflows table cell on mobile view."]
    ]

    t3 = doc.add_table(rows=len(tax_data) + 1, cols=4)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t3, color="000000", sz="4")
    w_t3 = [Inches(0.8), Inches(1.4), Inches(2.3), Inches(2.2)]

    for c_idx, cell in enumerate(t3.rows[0].cells):
        cell.width = w_t3[c_idx]
        format_cell(cell, tax_headers[c_idx], bold=True, font_size=10, font_name="Times New Roman",
                    bg_hex="F2F2F2", align=WD_ALIGN_PARAGRAPH.CENTER)

    for r_idx, row in enumerate(tax_data):
        cells = t3.rows[r_idx + 1].cells
        for c_idx, cell in enumerate(cells):
            cell.width = w_t3[c_idx]
            val = row[c_idx]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(cell, val, bold=(c_idx == 0), font_size=9.5, font_name="Times New Roman", align=align)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)

    # =========================================================================
    # TEST PLAN
    # =========================================================================
    add_subheading(doc, "Test Plan:-")

    add_body_p(doc, "TP-01", bold_prefix="1. Test Plan ID: ")
    add_body_p(doc, "Nagar Drishti – Civic Issue Management Platform", bold_prefix="2. Project Name: ")
    add_body_p(doc, "The objective of this test plan is to verify that the Nagar Drishti application functions correctly, validates user inputs properly, and stores registration and complaint data accurately in the SQLite database.", bold_prefix="3. Objective: ")

    add_body_p(doc, "The following features are included in testing:", bold_prefix="4. Scope of Testing: ")
    add_bullet_p(doc, "Civic complaint information home page and authority dashboard")
    add_bullet_p(doc, "Navigation between website pages and API endpoints")
    add_bullet_p(doc, "User registration and login")
    add_bullet_p(doc, "Name, email, mobile number, and password validation")
    add_bullet_p(doc, "Regular Expression validation")
    add_bullet_p(doc, "Civic complaint submission and GPS location handling")
    add_bullet_p(doc, "SQLite database storage")
    add_bullet_p(doc, "Empty field validation")
    add_bullet_p(doc, "Basic user interface functionality")

    add_body_p(doc, "5. Testing Types", bold_prefix="")
    types_data = [
        ["Testing Type", "Purpose"],
        ["Functional Testing", "To verify that website functions work as expected."],
        ["Validation Testing", "To verify that incorrect user inputs are rejected."],
        ["Regular Expression Testing", "To verify name, email, and mobile input patterns."],
        ["User Interface Testing", "To verify layout, buttons, and error display."],
        ["Database Testing", "To verify that data is correctly stored in SQLite."]
    ]
    t4 = doc.add_table(rows=len(types_data), cols=2)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t4, color="000000", sz="4")
    for r_idx, row in enumerate(t4.rows):
        is_hdr = (r_idx == 0)
        bg = "F2F2F2" if is_hdr else None
        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(2.5) if c_idx == 0 else Inches(4.2)
            format_cell(cell, types_data[r_idx][c_idx], bold=is_hdr, font_size=10, font_name="Times New Roman", bg_hex=bg)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(6)

    add_body_p(doc, "6. Test Environment", bold_prefix="")
    env_data = [
        ["Component", "Environment"],
        ["Operating System", "Windows 11"],
        ["Web Server", "FastAPI / Uvicorn Server"],
        ["Database Server", "SQLite 3"],
        ["Frontend Framework", "React 18 + Vite"],
        ["Programming Language", "Python 3.10 & JavaScript"],
        ["Web Browser", "Google Chrome, Microsoft Edge"],
        ["Testing Tool", "Pytest 9.1 & FastAPITestClient"]
    ]
    t5 = doc.add_table(rows=len(env_data), cols=2)
    t5.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t5, color="000000", sz="4")
    for r_idx, row in enumerate(t5.rows):
        is_hdr = (r_idx == 0)
        bg = "F2F2F2" if is_hdr else None
        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(2.5) if c_idx == 0 else Inches(4.2)
            format_cell(cell, env_data[r_idx][c_idx], bold=is_hdr, font_size=10, font_name="Times New Roman", bg_hex=bg)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(6)

    add_body_p(doc, "7. Features to be Tested", bold_prefix="")
    for f_item in [
        "Home page / dashboard loading", "Page navigation", "User registration",
        "Name validation", "Email validation", "Mobile number validation",
        "Password validation", "Complaint submission", "Empty field validation",
        "Database insertion", "Regular Expression validation"
    ]:
        add_bullet_p(doc, f_item)

    add_body_p(doc, "8. Features Not Tested", bold_prefix="")
    add_body_p(doc, "The following features are outside the scope of this project:")
    for f_not in [
        "Online payment gateway integration", "Third-party SMS OTP gateway",
        "Performance / load testing (>10,000 users)", "Hardware security penetration testing"
    ]:
        add_bullet_p(doc, f_not)

    add_body_p(doc, "9. Pass/Fail Criteria", bold_prefix="")
    add_body_p(doc, "Pass Criteria:", bold_prefix="")
    add_bullet_p(doc, "All valid inputs should be accepted.")
    add_bullet_p(doc, "Invalid inputs should be rejected.")
    add_bullet_p(doc, "Regular Expression validation should work correctly.")
    add_bullet_p(doc, "Registration and complaints should be stored in SQLite.")
    add_bullet_p(doc, "Website navigation should work correctly.")
    add_bullet_p(doc, "All expected results should match the actual results.")

    add_body_p(doc, "Fail Criteria:", bold_prefix="")
    add_bullet_p(doc, "Valid input is rejected.")
    add_bullet_p(doc, "Invalid input is accepted.")
    add_bullet_p(doc, "Data is not stored correctly in the database.")
    add_bullet_p(doc, "Any major website function does not work.")
    add_bullet_p(doc, "Expected and actual results do not match.")

    add_body_p(doc, "10. Test Deliverables", bold_prefix="")
    add_body_p(doc, "The following testing documents and results are prepared:")
    for deliv in [
        "Test Plan", "Test Cases", "Regular Expression Test Cases",
        "Bug Taxonomy", "Test Execution Results", "Pass/Fail Summary", "Final Test Report"
    ]:
        add_bullet_p(doc, deliv)

    add_body_p(doc, "11. Test Schedule", bold_prefix="")
    sched_data = [
        ["Activity", "Status"],
        ["Test Planning", "Completed"],
        ["Test Case Preparation", "Completed"],
        ["Regex Test Case Preparation", "Completed"],
        ["Test Environment Setup", "Completed"],
        ["Test Execution", "Completed"],
        ["Bug Recording", "Completed"],
        ["Test Summary Preparation", "Completed"]
    ]
    t6 = doc.add_table(rows=len(sched_data), cols=2)
    t6.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t6, color="000000", sz="4")
    for r_idx, row in enumerate(t6.rows):
        is_hdr = (r_idx == 0)
        bg = "F2F2F2" if is_hdr else None
        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(3.2) if c_idx == 0 else Inches(3.5)
            format_cell(cell, sched_data[r_idx][c_idx], bold=is_hdr, font_size=10, font_name="Times New Roman", bg_hex=bg)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(6)

    add_body_p(doc, "12. Overall Test Result", bold_prefix="")
    add_body_p(doc, "A total of 21 test cases are planned/executed for the project. The test cases cover functional features, form validation, Regular Expression patterns, and database operations.")
    add_body_p(doc, "Total Test Cases: 21\nPassed: 21\nFailed: 0\nPass Percentage: 100%\nOverall Status: PASS")

    doc.add_page_break()

    # =========================================================================
    # TEST EXECUTION REPORT
    # =========================================================================
    add_subheading(doc, "Test Execution Report:-")

    add_body_p(doc, "Test Execution Summary", bold_prefix="")
    summary_data = [
        ["Parameter", "Result"],
        ["Project Name", "Nagar Drishti"],
        ["Total Test Cases", "21"],
        ["Passed Test Cases", "21"],
        ["Failed Test Cases", "0"],
        ["Blocked Test Cases", "0"],
        ["Pass Percentage", "100%"],
        ["Status", "PASS"]
    ]
    t7 = doc.add_table(rows=len(summary_data), cols=2)
    t7.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t7, color="000000", sz="4")
    for r_idx, row in enumerate(t7.rows):
        is_hdr = (r_idx == 0)
        bg = "F2F2F2" if is_hdr else None
        for c_idx, cell in enumerate(row.cells):
            cell.width = Inches(3.2) if c_idx == 0 else Inches(3.5)
            format_cell(cell, summary_data[r_idx][c_idx], bold=is_hdr or c_idx==0, font_size=10, font_name="Times New Roman", bg_hex=bg)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)

    add_body_p(doc, "Test Execution Results", bold_prefix="")
    matrix_headers = ["Test Case ID", "Test Scenario", "Expected Result", "Actual Result", "Status"]
    matrix_data = [
        ["TC01", "Verify Home Page", "Home page should load successfully", "Home page loaded successfully", "PASS"],
        ["TC02", "Verify Registration Page Navigation", "Registration page should open", "Registration page opened successfully", "PASS"],
        ["TC03", "Verify Valid Registration", "User should be registered and data stored", "Registration successful and data stored", "PASS"],
        ["TC04", "Verify Name Regex Validation", "Reject numbers in name field", "Rejected numbers in name successfully", "PASS"],
        ["TC05", "Verify Email Regex Validation", "Reject invalid email format", "Rejected invalid email format", "PASS"],
        ["TC06", "Verify Mobile Number Validation", "Accept only 10-digit mobile number", "Accepted only 10-digit mobile number", "PASS"],
        ["TC07", "Verify Password Validation", "Reject password having less than 8 characters", "Rejected password with fewer than 8 chars", "PASS"],
        ["TC08", "Verify Empty Field Validation", "Reject form submission with empty fields", "Prevented submission with empty fields", "PASS"],
        ["TC09", "Verify Valid Complaint Submission", "Complaint should be stored in database", "Complaint submitted and stored successfully", "PASS"],
        ["TC10", "Verify Empty Complaint Submission", "Reject empty complaint title", "Prevented empty complaint submission", "PASS"],
        ["TC11", "Verify Users Table in SQLite", "Registered user details should be stored", "User details stored and verified in SQLite", "PASS"],
        ["TC12", "Verify Complaints Table in SQLite", "Complaint details should be stored", "Complaint details stored and verified", "PASS"],
        ["TC13", "Verify Name Regex with Valid Input", "Accept alphabets and space only", "Accepted alphabets and space", "PASS"],
        ["TC14", "Verify Name Regex with Numbers", "Reject numbers in name", "Rejected numbers in name", "PASS"],
        ["TC15", "Verify Email Regex with Valid Input", "Accept valid email address", "Accepted valid email address", "PASS"],
        ["TC16", "Verify Email Regex without @", "Reject email without @ and domain", "Rejected invalid email format", "PASS"],
        ["TC17", "Verify Mobile Regex with 10 Digits", "Accept exactly 10-digit number", "Accepted 10-digit mobile number", "PASS"],
        ["TC18", "Verify Mobile Regex with Fewer Digits", "Reject number having less than 10 digits", "Rejected number having less than 10 digits", "PASS"],
        ["TC19", "Verify Password Regex with 8+ Chars", "Accept password with at least 8 chars", "Accepted password with at least 8 chars", "PASS"],
        ["TC20", "Verify Password Regex with Less Chars", "Reject password with fewer than 8 chars", "Rejected password with fewer than 8 chars", "PASS"],
        ["TC21", "Verify Name Regex with Special Chars", "Reject name with special characters", "Rejected special characters in name", "PASS"]
    ]

    t8 = doc.add_table(rows=len(matrix_data) + 1, cols=5)
    t8.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t8, color="000000", sz="4")
    col_w_t8 = [Inches(0.8), Inches(1.8), Inches(1.8), Inches(1.8), Inches(0.5)]

    for c_idx, cell in enumerate(t8.rows[0].cells):
        cell.width = col_w_t8[c_idx]
        format_cell(cell, matrix_headers[c_idx], bold=True, font_size=9.5, font_name="Times New Roman",
                    bg_hex="F2F2F2", align=WD_ALIGN_PARAGRAPH.CENTER)

    for r_idx, row in enumerate(matrix_data):
        cells = t8.rows[r_idx + 1].cells
        for c_idx, cell in enumerate(cells):
            cell.width = col_w_t8[c_idx]
            val = row[c_idx]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 4] else WD_ALIGN_PARAGRAPH.LEFT
            format_cell(cell, val, bold=(c_idx in [0, 4]), font_size=9, font_name="Times New Roman", align=align)

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(8)

    add_body_p(doc, "Test Result", bold_prefix="")
    add_body_p(doc, "The Nagar Drishti platform was tested using 21 test cases. Functional testing, validation testing, Regular Expression testing, UI testing, and database testing were performed.")
    add_body_p(doc, "All 21 test cases passed successfully, and no failed test cases were observed during testing.")
    add_body_p(doc, "Result: PASS", bold_prefix="")

    doc.add_page_break()

    # =========================================================================
    # CHAPTER 8: OUTCOME
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 8: OUTCOME")

    add_body_p(doc, "The Nagar Drishti platform was successfully developed and tested using Python FastAPI, React, Vite, SQLite, and React Native. The application provides civic issue reporting, authority dashboards, and citizen tracking facilities. User registration details and civic complaints are successfully stored in the SQLite database.")

    add_body_p(doc, "Regular Expressions were successfully implemented to validate user inputs such as name, email, and mobile number. A total of 21 test cases were executed, and all 21 test cases passed successfully.")

    # =========================================================================
    # CHAPTER 9: CONCLUSION
    # =========================================================================
    add_chapter_heading(doc, "CHAPTER 9: CONCLUSION")

    add_body_p(doc, "The project successfully demonstrates the development and testing of a civic issue management platform. The implemented features such as municipal dashboard navigation, citizen registration, civic complaint reporting, database storage, and input validation worked as expected.")

    add_body_p(doc, "The testing process verified the functional behavior, input validation, Regular Expressions, database operations, and basic user interface. The project achieved a 100% test case pass rate, showing that the developed application meets its defined requirements.")

    # Save documents
    target1 = r"c:\Users\nehac\OneDrive\Desktop\Nagar_D\Nagar_Drishti_STQA_Mini_Project_Report.docx"
    target2 = r"C:\Users\nehac\Downloads\Nagar_Drishti_STQA_Mini_Project_Report.docx"
    
    doc.save(target1)
    print(f"Report saved to: {target1}")
    shutil.copyfile(target1, target2)
    print(f"Report copied to: {target2}")

if __name__ == "__main__":
    build_report()
