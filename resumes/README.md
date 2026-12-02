# Resumes for the QA bot

Put test resumes here (PDF, DOC, DOCX, RTF). The bot uploads every one of them on each page that has a file upload
(Resume Analyser, Skill Assessment, My Profile, Mock Interview…), and also tries files that must be rejected
(an empty PDF, a .txt and a 6 MB file, which it makes itself).

- Use test resumes only — no real candidates' personal details.
- `node qa.mjs … --allow-writes` sends the uploads for real and waits for the result (local and test only, never prod).
  Without it, on test / prod only the in-browser part is checked and nothing is uploaded.
