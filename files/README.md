# Test files for conditions

- `photo.png`: a small square photo (upload / crop).
- `big-photo.png`: over 5 MB, for the "File must be 5 MB or smaller." check.

Resumes for import tests are in ../resumes/.
- `big-resume.pdf`: over 5 MB (not a real resume), for the "File is too large" check.

Resume analyser checks (next-resume-analyser.md):
- `empty.pdf`, `empty.docx`: 0 bytes; the browser lets them through, the parser cannot read them.
- `text-renamed.pdf`: plain text with a .pdf name (not a real PDF).
- `not-a-resume.pdf`: a real one-page PDF of a cake recipe (not a resume).
- `resume.txt`, `resume` (no extension): refused as "Unsupported file format".
- `resume.doc`: a real Word 97 .doc (Swathi_Resume.docx converted with textutil).
- `UPPER-CASE.PDF`: Manikandan_Resume.pdf with an upper-case extension.
- `exactly-5mb.pdf`: Manikandan_Resume.pdf padded to exactly 5,242,880 bytes (the limit; only bigger is refused).

Mock interview checks (mock-interview.md):
- `qa-resume.txt`: a short plain-text resume, for "TXT is accepted".
- Also uses `resume.doc`, `resume`, `UPPER-CASE.PDF`, `exactly-5mb.pdf`, `big-photo.png` above.

Not in git (they are made from real resumes in ../resumes/, which hold personal data). Make them locally:
- `UPPER-CASE.PDF`: `cp resumes/Manikandan_Resume.pdf files/UPPER-CASE.PDF`
- `resume.doc`: `textutil -convert doc resumes/Swathi_Resume.docx -output files/resume.doc`
- `exactly-5mb.pdf`: `cp resumes/Manikandan_Resume.pdf files/exactly-5mb.pdf && truncate -s 5242880 files/exactly-5mb.pdf`
