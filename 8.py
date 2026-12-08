
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os
import json
import csv
import time

folder=Path(__file__).resolve().parent
load_dotenv(folder/".env")
key=os.getenv("OPENAI_API_KEY")
if not key:
    raise SystemExit("Не знайдено API-ключ у файлі .env")

client=OpenAI(api_key=key)
model="gpt-4o-mini"
results=[]

def ask(role,prompt,json_mode=False):
    options={
        "model":model,
        "messages":[
            {"role":"system","content":role},
            {"role":"user","content":prompt}
        ],
        "temperature":0.2,
        "max_tokens":1000
    }
    if json_mode:
        options["response_format"]={"type":"json_object"}
    try:
        response=client.chat.completions.create(**options)
        return response.choices[0].message.content or ""
    except Exception as e:
        raise SystemExit("Помилка API: "+str(e))

def planner(task):
    role=(
        "Ти агент-планувальник. "
        "Розділи завдання на 2–3 конкретні підзадачі. "
        "Поверни JSON з полями goal та steps. "
        "steps — список рядків українською. "
        "Не виконуй завдання, тільки склади план."
    )
    raw=ask(role,task,True)
    try:
        data=json.loads(raw)
        steps=data.get("steps",[])
        if not isinstance(steps,list) or not steps:
            raise ValueError("Немає плану")
        return [str(x) for x in steps[:3]]
    except (ValueError,TypeError):
        return ["Проаналізувати тему","Створити відповідь","Підготувати підсумок"]

def executor(task,step,previous):
    role=(
        "Ти агент-виконавець, спеціаліст із навчальних "
        "матеріалів про спорт і фітнес. "
        "Виконай лише надану підзадачу. "
        "Пиши українською. "
        "Не вигадуй результати досліджень."
    )
    prompt=(
        "Загальне завдання:\n"+task+
        "\n\nПоточна підзадача:\n"+step+
        "\n\nРезультати попередніх кроків:\n"+previous[-2500:]+
        "\n\nВиконай поточний крок."
    )
    return ask(role,prompt)

def reviewer(task,content):
    role=(
        "Ти агент-перевіряльник. "
        "Перевір повноту, логіку, точність та відповідність завданню. "
        "Вкажи можливі помилки й необхідні виправлення. "
        "Не стверджуй, що факти перевірені зовнішніми джерелами. "
        "Відповідай українською."
    )
    return ask(role,"Завдання:\n"+task+"\n\nРезультат:\n"+content)

def multi_agent(task,verbose=True):
    started=time.perf_counter()
    plan=planner(task)
    parts=[]
    for i,step in enumerate(plan,1):
        previous="\n\n".join(parts)
        answer=executor(task,step,previous)
        parts.append(f"Крок {i}. {step}\n{answer}")
    combined="\n\n".join(parts)
    review=reviewer(task,combined)
    final=ask(
        "Ти редактор підсумкової відповіді. "
        "Об'єднай результати агентів у логічний текст, "
        "враховуючи перевірку. Пиши українською.",
        "Завдання:\n"+task+
        "\n\nРобота виконавця:\n"+combined+
        "\n\nПеревірка:\n"+review
    )
    elapsed=round(time.perf_counter()-started,2)
    record={
        "task":task,
        "plan":plan,
        "execution":combined,
        "review":review,
        "final":final,
        "time":elapsed,
        "steps":len(plan)+3
    }
    if verbose:
        print("\nЗавдання:",task)
        print("План:",*plan,sep="\n")
        print("Результат виконавця:\n"+combined)
        print("Перевірка:\n"+review)
        print("Фінальна відповідь:\n"+final)
    return record

print("Завдання 1. Вибір задачі")
print("Підготовка навчальних матеріалів про спорт і фітнес")

print("\nЗавдання 2. Проєктування системи")
agents=[
    ["Планувальник","Розподіл завдання","Запит користувача",
     "Створення підзадач","План"],
    ["Виконавець","Виконання підзадач","План і попередні результати",
     "Підготовка матеріалу","Результат"],
    ["Перевіряльник","Оцінка результатів","Завдання і матеріал",
     "Перевірка помилок","Зауваження"]
]
for agent in agents:
    print(" | ".join(agent))

print("\nЗавдання 3. Схема взаємодії")
scheme=(
    "Користувач\n"
    "    |\n"
    "Агент-планувальник\n"
    "    |\n"
    "План і підзадачі\n"
    "    |\n"
    "Агент-виконавець\n"
    "    |\n"
    "Результати підзадач\n"
    "    |\n"
    "Агент-перевіряльник\n"
    "    |\n"
    "Перевірка та рекомендації\n"
    "    |\n"
    "Фінальна відповідь"
)
print(scheme)
(folder/"scheme.txt").write_text(scheme,encoding="utf-8")

print("\nЗавдання 4. Реалізація взаємодії агентів")
print("\nЗавдання 5. Тестування трьох задач")

tasks=[
    "Підготуй короткий навчальний матеріал для початківців "
    "про силові тренування. Поясни три поняття та створи "
    "три тестові запитання з відповідями.",

    "Підготуй навчальний матеріал про кардіотренування. "
    "Назви основні види кардіо, поясни їхню користь "
    "та сформулюй три запитання для перевірки знань.",

    "Підготуй короткий навчальний матеріал про "
    "розтяжку та відновлення після тренувань. "
    "Виділи головні поняття, сформулюй рекомендації "
    "і створи три контрольні запитання."
]

for i,task in enumerate(tasks,1):
    print("\nТест",i)
    record=multi_agent(task)
    record["number"]=i
    results.append(record)

with open(folder/"results.csv","w",encoding="utf-8-sig",newline="") as f:
    writer=csv.writer(f)
    writer.writerow([
        "№","Завдання","План","Результат виконавця",
        "Перевірка","Фінальний результат"
    ])
    for r in results:
        writer.writerow([
            r["number"],r["task"],"\n".join(r["plan"]),
            r["execution"],r["review"],r["final"]
        ])

print("\nЗавдання 6. Порівняння одного та декількох агентів")
comparison_task=tasks[0]

started=time.perf_counter()
single=ask(
    "Ти навчальний помічник із теми спорту і фітнесу. "
    "Самостійно виконай усе завдання. "
    "Відповідай українською.",
    comparison_task
)
single_time=round(time.perf_counter()-started,2)
multi=results[0]

comparison_prompt=(
    "Порівняй два результати виконання однакового завдання. "
    "Оціни якість, повноту та можливість перевірки. "
    "Урахуй кількість кроків і час роботи. "
    "Поясни, чи завжди кілька агентів доцільні. "
    "Не вигадуй незалежної перевірки фактів.\n\n"
    "Завдання:\n"+comparison_task+
    "\n\nОдин агент:\n"+single+
    f"\nЧас: {single_time} с. Кроків: 1.\n"
    "\nМультиагентна система:\n"+multi["final"]+
    f"\nЧас: {multi['time']} с. "
    f"Кроків: {multi['steps']}.\n"
    "Перевірка:\n"+multi["review"]
)
comparison=ask(
    "Ти аналітик AI-систем. Об'єктивно порівнюй результати.",
    comparison_prompt
)
print("Один агент:\n"+single)
print("Декілька агентів:\n"+multi["final"])
print("Час одного агента:",single_time)
print("Час декількох агентів:",multi["time"])
print("Порівняння:\n"+comparison)

print("\nЗавдання 7. Ознайомлення з MCP")

mcp_theory="""Model Context Protocol (MCP) — протокол для стандартизованого
підключення AI-застосунків до зовнішніх інструментів і даних.

MCP Client — компонент, який звертається до MCP Server.
MCP Server — компонент, який надає інструменти та ресурси.
Tool — доступна дія, яку можна викликати з параметрами.
Resource — доступне джерело даних або інформації.

Схема:
Користувач → AI-застосунок → MCP Client → MCP Server
→ Tool або Resource → Результат → AI-модель → Відповідь.

MCP не замінює мовну модель, а стандартизує спосіб
підключення зовнішніх можливостей."""
print(mcp_theory)

print("\nЗавдання 8. Демонстрація MCP")
print("Спрощена демонстраційна модель взаємодії MCP")

resource_folder=folder/"resources"
resource_folder.mkdir(exist_ok=True)

resources={
    "strength.txt":"Силові тренування розвивають силу. "
    "Приклади: присідання, віджимання, випади та вправи з гантелями.",
    "cardio.txt":"Кардіо допомагає підтримувати витривалість. "
    "Приклади: ходьба, біг, плавання та велосипед.",
    "stretching.txt":"Розтяжка сприяє підтриманню гнучкості. "
    "Вправи виконують плавно, без сильного болю."
}
for filename,content in resources.items():
    (resource_folder/filename).write_text(content,encoding="utf-8")

class DemoMCPServer:
    def list_tools(self):
        return [{
            "name":"read_fitness_file",
            "description":"Читання навчального документа",
            "input":"Назва TXT-файлу",
            "output":"Вміст документа"
        }]

    def call_tool(self,name,arguments):
        if name!="read_fitness_file":
            return {"error":"Невідомий інструмент"}
        filename=arguments.get("filename","")
        if filename not in resources:
            return {"error":"Документ не знайдено"}
        content=(resource_folder/filename).read_text(encoding="utf-8")
        return {"source":filename,"content":content}

class DemoMCPClient:
    def __init__(self,server):
        self.server=server

    def list_tools(self):
        return self.server.list_tools()

    def call_tool(self,name,arguments):
        return self.server.call_tool(name,arguments)

server=DemoMCPServer()
mcp_client=DemoMCPClient(server)

question="Які вправи належать до силових тренувань?"
print("Запит користувача:",question)
print("Доступні інструменти:",mcp_client.list_tools())

selection=ask(
    "Ти AI-агент, який вибирає документ для пошуку. "
    "Поверни JSON із полем filename. "
    "Можливі файли: strength.txt, cardio.txt, stretching.txt.",
    "Запитання: "+question,True
)
try:
    selected=json.loads(selection).get("filename","strength.txt")
except json.JSONDecodeError:
    selected="strength.txt"

tool_result=mcp_client.call_tool(
    "read_fitness_file",{"filename":selected}
)
print("Викликаний інструмент: read_fitness_file")
print("Результат:",tool_result)

mcp_answer=ask(
    "Ти AI-агент. Відповідай на запитання лише за даними "
    "зовнішнього інструмента. Якщо даних немає, повідом про це.",
    "Запитання:\n"+question+
    "\n\nРезультат інструмента:\n"+
    json.dumps(tool_result,ensure_ascii=False)
)
print("Відповідь AI-моделі:\n"+mcp_answer)

mcp_explanation=(
    "У демонстрації AI-модель вибрала файл, "
    "клієнт звернувся до інструмента сервера, "
    "сервер повернув вміст TXT-документа, "
    "а модель сформувала відповідь за отриманими даними. "
    "Це спрощена імітація архітектури MCP, "
    "а не реальний MCP-сервер."
)

print("\nЗавдання 9. Аналіз підходів")

approaches=[
    ["Один агент",
     "Простота, менше викликів моделі",
     "Складніше перевіряти окремі етапи",
     "Низька"],
    ["Мультиагентна система",
     "Розподіл ролей, окрема перевірка",
     "Більше викликів і складність координації",
     "Середня"],
    ["Система з MCP",
     "Стандартизований доступ до інструментів",
     "Потребує налаштування клієнта й сервера",
     "Середня або висока"]
]

for row in approaches:
    print(" | ".join(row))

analysis=ask(
    "Ти аналітик AI-систем. Підготуй короткий "
    "підсумковий аналіз українською.",
    "Порівняй одного AI-агента, мультиагентну систему "
    "та систему з MCP за перевагами, недоліками і складністю. "
    "Поясни, коли кожен підхід доцільний. "
    "Зверни увагу, що MCP у цій роботі "
    "демонструється імітаційною моделлю.\n\n"
    "Порівняння одного й кількох агентів:\n"+comparison
)
print(analysis)

report=[
    "# Лабораторна робота №8",
    "Тема: Мультиагентні системи та протокол MCP.",
    "Предметна область: Спорт і фітнес.",
    "Мета: дослідити взаємодію агентів та архітектуру MCP.",
    "## Завдання 1. Вибір задачі",
    "Підготовка навчальних матеріалів про фітнес.",
    "## Завдання 2. Проєктування агентів",
    "| Агент | Мета | Вхідні дані | Завдання | Результат |\n"
    "|---|---|---|---|---|"
]
for row in agents:
    report.append("| "+" | ".join(row)+" |")

report.extend([
    "## Завдання 3. Схема взаємодії",
    "```\n"+scheme+"\n```",
    "## Завдання 4. Реалізація",
    "Використано одну LLM із різними ролями: "
    "планувальник, виконавець і перевіряльник.",
    "## Завдання 5. Тестування",
    "| № | Завдання | План | Результат виконавця | Перевірка | Фінальний результат |\n"
    "|---|---|---|---|---|---|"
])

for r in results:
    report.append(
        f"| {r['number']} | {r['task']} | "
        +"; ".join(r["plan"]).replace("|","/")+" | "
        +r["execution"].replace("\n"," ").replace("|","/")+" | "
        +r["review"].replace("\n"," ").replace("|","/")+" | "
        +r["final"].replace("\n"," ").replace("|","/")+" |"
    )

report.extend([
    "## Завдання 6. Порівняння агентів",
    f"Час одного агента: {single_time} с.",
    f"Час мультиагентної системи: {multi['time']} с.",
    "Результат одного агента:\n\n"+single,
    "Результат мультиагентної системи:\n\n"+multi["final"],
    "Порівняння:\n\n"+comparison,
    "## Завдання 7. MCP",
    mcp_theory,
    "## Завдання 8. Демонстрація MCP",
    mcp_explanation,
    "Запит: "+question,
    "Виклик інструмента: read_fitness_file",
    "Результат:\n\n"+json.dumps(tool_result,ensure_ascii=False,indent=2),
    "Відповідь:\n\n"+mcp_answer,
    "## Завдання 9. Порівняльний аналіз",
    "| Підхід | Переваги | Недоліки | Складність |\n"
    "|---|---|---|---|"
])

for row in approaches:
    report.append("| "+" | ".join(row)+" |")

report.extend([
    "## Висновки",
    analysis,
    "## Запуск",
    "Встановити: pip install openai python-dotenv",
    "Створити локальний файл .env з OPENAI_API_KEY.",
    "Запустити 8.py."
])

(folder/"README.md").write_text(
    "\n\n".join(report),encoding="utf-8"
)
(folder/"results.txt").write_text(
    "\n\n".join(report),encoding="utf-8"
)
(folder/"mcp_demo.json").write_text(
    json.dumps({
        "type":"MCP architecture simulation",
        "question":question,
        "selected_file":selected,
        "tool":"read_fitness_file",
        "tool_result":tool_result,
        "answer":mcp_answer
    },ensure_ascii=False,indent=4),
    encoding="utf-8"
)
(folder/".gitignore").write_text(
    ".env\n.venv/\nvenv/\n__pycache__/\n",encoding="utf-8"
)
