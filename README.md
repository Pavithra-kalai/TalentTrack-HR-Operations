# TalentTrack HR Operations

TalentTrack HR Operations is a professional recruitment and onboarding support system built using Python, Flask, SQLite, HTML, and CSS. It helps HR teams manage candidate intake, resume uploads, screening, interview feedback, offer status, onboarding documents, and analytics from one secure dashboard.

## Login

```text
Username: admin
Password: admin123
```

## Features

- Secure HR login and logout
- Candidate registration
- Resume upload for PDF, DOC, and DOCX files
- Candidate search by name, role, phone, qualification, or skills
- Screening status tracking
- Offer status tracking
- Candidate edit and delete
- Interview scheduling
- Technical score and communication score
- Interview feedback and final result update
- Employee onboarding document checklist
- Live dashboard metrics
- Candidate and offer analytics
- CSV export for candidate records

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- Jinja Templates

## How to Run in CMD

```cmd
cd /d C:\HR-Recruitment-System
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open:

```text
http://127.0.0.1:5000
```

## Project Structure

```text
HR-Recruitment-System/
  app.py
  database.db
  requirements.txt
  README.md
  uploads/
  static/
    style.css
  templates/
    login.html
    base.html
    index.html
    add_candidate.html
    edit_candidate.html
    candidates.html
    interview.html
    documents.html
    reports.html
```

## Resume Description

TalentTrack HR Operations - Recruitment and Employee Documentation Support System  
Technologies: Python, Flask, SQLite, HTML, CSS

- Developed secure HR login, resume upload, candidate search, interview feedback, and recruitment analytics modules using Flask and SQLite.
- Built candidate lifecycle tracking from resume screening and interview scheduling to offer management and onboarding document verification.
- Implemented candidate edit/delete, CSV export, technical and communication scoring, and live dashboard metrics for HR operations.

## Future Enhancements

- Role-based login for HR admin and recruiter
- Email interview reminders
- PDF report generation
- Resume parsing
- Cloud deployment

