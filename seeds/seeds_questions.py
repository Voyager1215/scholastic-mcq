"""
Run once after create_all to seed chapters, topics, and questions from the Excel.

Usage:
    python seeds/seed_questions.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
from db.database import SessionLocal
from models.models import Chapter, Topic, Question, CorrectOptionEnum

EXCEL_PATH = os.getenv("SEED_EXCEL", "Book3.xlsx")

OPTION_MAP = {
    "option a": CorrectOptionEnum.option_a,
    "option b": CorrectOptionEnum.option_b,
    "option c": CorrectOptionEnum.option_c,
    "option d": CorrectOptionEnum.option_d,
}


def run():
    df = pd.read_excel(EXCEL_PATH, header=0, dtype=str)
    df.columns = ["chapter", "topic", "question", "option_a", "option_b", "option_c", "option_d", "correct"]
    df = df.fillna("")
    df = df[df["chapter"].str.strip() != ""]
    df = df[df["question"].str.strip() != ""]

    # normalise whitespace
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].str.strip()

    db = SessionLocal()
    chapter_cache: dict[str, Chapter] = {}
    topic_cache:   dict[tuple, Topic]  = {}

    try:
        for _, row in df.iterrows():
            ch_name  = row["chapter"]
            top_name = row["topic"]

            # chapter
            if ch_name not in chapter_cache:
                ch = db.query(Chapter).filter_by(name=ch_name).first()
                if not ch:
                    ch = Chapter(name=ch_name)
                    db.add(ch)
                    db.flush()
                chapter_cache[ch_name] = ch
            chapter = chapter_cache[ch_name]

            # topic
            key = (chapter.id, top_name)
            if key not in topic_cache:
                tp = db.query(Topic).filter_by(chapter_id=chapter.id, name=top_name).first()
                if not tp:
                    tp = Topic(chapter_id=chapter.id, name=top_name)
                    db.add(tp)
                    db.flush()
                topic_cache[key] = tp
            topic = topic_cache[key]

            # correct option
            correct_raw = row["correct"].lower().strip()
            correct_opt = OPTION_MAP.get(correct_raw)
            if correct_opt is None:
                print(f"  ⚠ Unknown correct value '{row['correct']}' — skipping row")
                continue

            q = Question(
                topic_id       = topic.id,
                text           = row["question"],
                option_a       = row["option_a"],
                option_b       = row["option_b"],
                option_c       = row["option_c"],
                option_d       = row["option_d"],
                correct_option = correct_opt,
            )
            db.add(q)

        db.commit()
        print(f"✓ Seeded {len(df)} questions across {len(chapter_cache)} chapters.")
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    run()