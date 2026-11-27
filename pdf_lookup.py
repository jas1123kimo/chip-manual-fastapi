"""用關鍵字在一份可選取文字的 PDF 中查找原文及頁碼。"""
import argparse
from pathlib import Path

from pypdf import PdfReader


# 練習用的中英詞彙對照，可以自行加入新詞。
TERMS = {
    "重置": "reset",
    "復位": "reset",
    "電壓": "supply voltage",
    "溫度": "temperature",
}


def find_evidence(question: str, pdf: Path) -> list[tuple[int, str]]:
    question = question.strip().casefold()
    if not question:
        return []
    terms = {en for zh, en in TERMS.items() if zh in question or en in question}
    if not terms:
        terms = {question}

    matches = []
    for page_number, page in enumerate(PdfReader(pdf).pages, start=1):
        for line in (page.extract_text() or "").splitlines():
            if any(term in line.casefold() for term in terms):
                matches.append((page_number, line.strip()))
    return matches


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="中文問題或英文關鍵字")
    parser.add_argument("--pdf", type=Path,
                        default=Path(__file__).with_name("demo_manual.pdf"))
    args = parser.parse_args()
    hits = find_evidence(args.question, args.pdf)
    for page, passage in hits:
        print(f"第 {page} 頁｜{passage}")
    if not hits:
        print("找不到相關原文。")
