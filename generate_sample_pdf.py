from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

SAMPLE = [
    {
        "q": "What is the capital of France?",
        "opts": ["Berlin", "Madrid", "Paris", "Rome"],
        "ans": "C",
    },
    {
        "q": "Which language is primarily used for web styling?",
        "opts": ["Python", "CSS", "Java", "C++"],
        "ans": "B",
    },
    {
        "q": "Which planet is known as the Red Planet?",
        "opts": ["Earth", "Venus", "Jupiter", "Mars"],
        "ans": "D",
    },
    {
        "q": "What does HTTP stand for?",
        "opts": [
            "HyperText Transfer Protocol",
            "High Transfer Text Protocol",
            "Hyperlink Transport Protocol",
            "HyperText Transport Process",
        ],
        "ans": "A",
    },
    {
        "q": "Which data structure uses LIFO order?",
        "opts": ["Queue", "Stack", "Linked List", "Tree"],
        "ans": "B",
    },
    {
        "q": "In Python, which keyword defines a function?",
        "opts": ["function", "fun", "def", "define"],
        "ans": "C",
    },
    {
        "q": "Which SQL clause is used to filter rows?",
        "opts": ["GROUP BY", "ORDER BY", "WHERE", "HAVING"],
        "ans": "C",
    },
    {
        "q": "Which protocol is used to send email?",
        "opts": ["FTP", "SMTP", "IMAP", "SSH"],
        "ans": "B",
    },
    {
        "q": "What does CPU stand for?",
        "opts": [
            "Central Processing Unit",
            "Computer Personal Unit",
            "Central Process Utility",
            "Control Processing Unit",
        ],
        "ans": "A",
    },
    {
        "q": "Which is NOT a primitive type in Java?",
        "opts": ["int", "boolean", "String", "char"],
        "ans": "C",
    },
]


def build(path="sample_questions.pdf"):
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=50, rightMargin=50, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    q_style = ParagraphStyle("Q", parent=styles["Normal"], fontSize=12, leading=16, spaceAfter=6, fontName="Helvetica-Bold")
    opt_style = ParagraphStyle("OPT", parent=styles["Normal"], fontSize=11, leading=14, leftIndent=20)
    ans_style = ParagraphStyle("ANS", parent=styles["Normal"], fontSize=11, leading=14, textColor="#16a34a", spaceAfter=14, fontName="Helvetica-Oblique")

    flow = [Paragraph("Sample Exam Questions", styles["Title"]), Spacer(1, 12)]
    letters = ["A", "B", "C", "D", "E", "F"]
    for i, item in enumerate(SAMPLE, 1):
        flow.append(Paragraph(f"Q{i}) {item['q']}", q_style))
        for j, opt in enumerate(item["opts"]):
            flow.append(Paragraph(f"{letters[j]}) {opt}", opt_style))
        flow.append(Paragraph(f"Answer: {item['ans']}", ans_style))

    doc.build(flow)
    print(f"Wrote {path} with {len(SAMPLE)} questions")


if __name__ == "__main__":
    build()
