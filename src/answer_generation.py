import re
import sqlite3
from pathlib import Path
import pandas as pd

METHODS={1:"Count one canonical delivered, non-test event per order ID across the full observation period.",2:"Sum delivered GMV and add the linked negative refund GMV by canonical city, since launch.",3:"Night delivered orders divided by all delivered orders since launch; night is 00:00–04:00 IST.",4:"Mean delivered-order GMV split by the same IST night boundary, since launch.",5:"Delivered rows with delivered_minutes <= promised_minutes divided by delivered rows for each daypart.",6:"Sum supplied revenue less hour-specific rider and packaging costs; subtract store-night fixed costs for the night group, including zero-order nights, then divide by daypart order count.",7:"For each city, night contribution includes variable contribution and every enabled store-night fixed cost, divided by night delivered orders.",8:"Customers with at least two night orders divided by customers with at least one night order, since launch.",9:"Linked refunded GMV magnitude divided by delivered GMV, assigned by the parent order's daypart.",10:"Raw row count less distinct normalized order IDs, counting exact and logical duplicate event rows once.",11:"Raw source rows marked legacy_pos or with an explicit Z UTC suffix.",12:"Night orders are divided by all uniquely assigned customers in each arm, retaining assigned users with zero orders; lift is treatment/control minus one."}
INTERPRETATIONS={1:"This is the cleaned all-period delivered order denominator used throughout.",2:"Cities are ranked by net delivered GMV after linked refunds; the highest rank leads on net merchandise value, not necessarily contribution.",3:"This is night demand's share of post-launch delivered orders.",4:"The daypart AOV values quantify basket size differences; AOV alone does not establish profitability.",5:"Compare service reliability across dayparts; on-time delivery is a customer experience measure, not a cost result.",6:"Negative night contribution means night variable revenue does not cover rider, packaging, and fixed store costs per order under supplied definitions.",7:"The returned city has the most negative night contribution per night order after city store-night costs.",8:"This describes repeat behavior among night adopters; it is not an experiment effect.",9:"Refund rates use linked negative refund GMV and delivered GMV; they are separate from the supplied contribution definition.",10:"Both exact and canonical logical duplicate rows are included in this removal count.",11:"UTC-stamped source rows are converted to IST before all time-based classification.",12:"This is an intent-to-treat assigned-user comparison; inferential results are in experiment_summary.json."}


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
            rows.append({"question_number":number,"business_question":descriptions.get(number,""),"answer":data.to_json(orient="records"),"sql":query,"methodology":METHODS[number],"interpretation":INTERPRETATIONS[number]})
    answers=pd.DataFrame(rows).sort_values("question_number")
    Path(output_csv).parent.mkdir(parents=True,exist_ok=True)
    Path(report_path).parent.mkdir(parents=True,exist_ok=True)
    answers.to_csv(output_csv,index=False)
    with Path(report_path).open("w",encoding="utf-8") as report:
        report.write("# Business answers\n\nAnswers are computed by executing the SQL below against `outputs/zippto.sqlite`. Monetary values are INR.\n")
        for row in answers.to_dict("records"):
            report.write(f"\n## Question {row['question_number']}\n\n**Business question:** {row['business_question']}\n\n**Calculated answer:** `{row['answer']}`\n\n**Methodology:** {row['methodology']}\n\n**Business interpretation:** {row['interpretation']}\n\n```sql\n{row['sql']}\n```\n")
    return answers
