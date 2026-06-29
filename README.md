# Exam Simulator

Desktop app that turns a PDF of multiple-choice questions into a timed simulated exam.
Built with Python + Tkinter (no extra runtime). PDF parsing uses `pdfplumber`.

## Features
- Load any PDF in the supported question format
- Configurable time limit, pass mark, and number of questions
- Shuffled question order
- Live countdown timer
- Auto-submit when time runs out
- Score + Pass/Fail verdict
- Review of wrong answers with the correct answer highlighted

## How to run
```bash
python exam_simulator.py
```

To generate a sample PDF you can experiment with:
```bash
python generate_sample_pdf.py
```
This creates `sample_questions.pdf` in the same folder.

## Expected PDF format
Each question must follow this pattern (one question per block, blank line between blocks is optional):

```
Q1) Question text goes here?
A) First option
B) Second option
C) Third option
D) Fourth option
Answer: B
```

Accepted variations:
- Question prefix: `Q1)`, `Q1.`, `Question 1)`, or just `1.` / `1)`
- Option prefix: `A)` or `A.` (letters A–H supported)
- Answer line: `Answer: B`, `Ans: B`, `Correct Answer: B`, or with a leading marker like `✔ Correct Answer: B` / `* Answer: B`
- Optional metadata line between question and options: `Domain: ...`, `Category: ...`, `Topic: ...`, `Section: ...`, `Subject: ...` (shown above the question during the exam)

Notes:
- The answer line must appear immediately after the options for that question.
- Each question needs at least 2 options and exactly one answer letter.
- Long question or option text wrapped across multiple lines is fine — the parser joins them.

## Files
- `exam_simulator.py` — the desktop app
- `generate_sample_pdf.py` — generates a 10-question sample PDF
- `sample_questions.pdf` — generated sample (after you run the generator)
