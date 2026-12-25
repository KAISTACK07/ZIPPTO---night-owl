import re
import sqlite3
from pathlib import Path
import pandas as pd


def generate_answers(database_path, answers_sql, questions_path, output_csv, report_path):
    sql_text=Path(answers_sql).read_text(encoding="utf-8")
    blocks=re.split(r"(?m)^--\s*(\d+)\..*$",sql_text)
    question_text=Path(questions_path).read_text(encoding="utf-8")
    descriptions={int(n):text.strip() for n,text in re.findall(r"(?m)^(\d+)\.\s+(.+)$",question_text)}
    rows=[]
    with sqlite3.connect(database_path) as connection:
        for idx in range(1,len(blocks),2):
            number=int(blocks[idx]); query=blocks[idx+1].strip()
            data=pd.read_sql_query(query,connection)
            rows.append({"question_number":number,"business_question":descriptions.get(number,""),"answer":data.to_json(orient="records"),"sql":query,"methodology":"Executed against the cleaned SQLite analytical database; customer-level denominators include assigned customers with zero orders where relevant.","interpretation":"See the answer value and compare night and day results using the documented business definitions."})
    answers=pd.DataFrame(rows).sort_values("question_number")
    Path(output_csv).parent.mkdir(parents=True,exist_ok=True)
    Path(report_path).parent.mkdir(parents=True,exist_ok=True)
    answers.to_csv(output_csv,index=False)
    with Path(report_path).open("w",encoding="utf-8") as report:
        report.write("# Business answers\n\nAnswers are computed by executing the SQL below against `outputs/zippto.sqlite`. Monetary values are INR.\n")
        for row in answers.to_dict("records"):
            report.write(f"\n## Question {row['question_number']}\n\n**Business question:** {row['business_question']}\n\n**Calculated answer:** `{row['answer']}`\n\n**Methodology:** {row['methodology']}\n\n**Business interpretation:** {row['interpretation']}\n\n```sql\n{row['sql']}\n```\n")
    return answers
