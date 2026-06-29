import re
import pdfplumber


def parse_pdf(path):
    parts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return parse_text("\n".join(parts))


def parse_text(text):
    lines = [ln.rstrip() for ln in text.splitlines()]

    q_re = re.compile(r"^\s*(?:Q|Question\s*)?(\d+)[\.\)\:]\s+(.+)$", re.IGNORECASE)
    opt_re = re.compile(r"^\s*\(?([A-Ha-h])[\.\)]\s+(.+)$")
    ans_re = re.compile(
        r"^\s*[^\w(]{0,4}\s*(?:Answer|Ans|Correct(?:\s*Answer)?)\s*[\:\-]?\s*\(?([A-Ha-h])\)?\b",
        re.IGNORECASE,
    )
    meta_re = re.compile(r"^\s*(Domain|Category|Topic|Section|Subject)\s*[:\-]\s*(.+)$", re.IGNORECASE)

    questions = []
    current = None
    in_options = False

    def push():
        nonlocal current
        if current and current["options"] and current["answer"]:
            questions.append(current)
        current = None

    for ln in lines:
        if not ln.strip():
            continue

        m_ans = ans_re.match(ln)
        if m_ans and current is not None:
            current["answer"] = m_ans.group(1).upper()
            push()
            in_options = False
            continue

        m_meta = meta_re.match(ln)
        if m_meta and current is not None and not in_options:
            current["domain"] = m_meta.group(2).strip()
            continue

        m_opt = opt_re.match(ln)
        if m_opt and current is not None:
            in_options = True
            current["options"].append([m_opt.group(1).upper(), m_opt.group(2).strip()])
            continue

        m_q = q_re.match(ln)
        if m_q:
            push()
            current = {"text": m_q.group(2).strip(), "options": [], "answer": None, "domain": None}
            in_options = False
            continue

        if current is not None:
            if in_options and current["options"]:
                current["options"][-1][1] += " " + ln.strip()
            else:
                current["text"] += " " + ln.strip()

    push()
    return questions
