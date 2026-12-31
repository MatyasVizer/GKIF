Answer the questions below. $source

$fields
$extra
## How to answer

Write a JSON list to `answers.json` in the folder that holds this file. One object per question, in this form:

    {"id": "Q0000000000", "answer": "...", "confidence": "high", "discrepancies": []}

- `answer`: $answer_form If you cannot determine the answer from the material, write "unknown".
- `confidence`: "high", "medium" or "low".
- `discrepancies`: a list of short strings, one for each thing in the material that does not agree or does not look right and that the reader of your answer should know about. An empty list when there is none.

Answer every question. Do not use the internet. Do not change any other file.

$questions
