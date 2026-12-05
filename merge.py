
import json

files = [
    "php.json",
    "javascript.json",
    "css.json",
    "html.json",
    "algorithms.json",
    "architecture_security.json",
    "backend_api.json",
    "frontend_react.json",
    "git_linux_docker.json",
    "sql.json"
]

all_questions = []

for filename in files:
    with open(filename, "r", encoding="utf-8") as file:
        questions = json.load(file)

    if not isinstance(questions, list):
        raise ValueError(f"{filename}: ожидался JSON-массив")

    all_questions.extend(questions)

    print(f"{filename}: {len(questions)} вопросов")

with open("questions.json", "w", encoding="utf-8") as file:
    json.dump(
        all_questions,
        file,
        ensure_ascii=False,
        indent=2
    )

print("-------------------------")
print("Всего вопросов:", len(all_questions))
print("Файл questions.json создан!")