from flask import Flask, render_template, request, jsonify
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import urllib.parse
import sys
import datetime  # Добавили для фиксации времени прихода

app = Flask(__name__)

# --- ДАННЫЕ СПИКЕРОВ ---
speakers = {
    "savvateev": {
        "full_name": "Алексей Савватеев",
        "photo": "Savvateev.jpg",
        "description": "Доктор физ-мат наук, легендарный популяризатор математики.",
        "lectures": [
            {"title": "Теория игр: Математика успеха", "date": "13 апреля", "time": "10:00", "room": "309",
             "info": "Стратегии победы в реальном мире."},
            {"title": "Магия простых чисел", "date": "14 апреля", "time": "12:00", "room": "315",
             "info": "Разбор чисел, на которых строится безопасность."},
            {"title": "Логика в жизни", "date": "15 апреля", "time": "14:00", "room": "305",
             "info": "Математический подход к решению бытовых задач."}
        ]
    },
    "raygorodskiy": {
        "full_name": "Андрей Райгородский",
        "photo": "Raigorodskii.jpg",
        "description": "Директор ФПМИ МФТИ. Ведущий мировой эксперт в области комбинаторики.",
        "lectures": [
            {"title": "Графы: Скелет интернета", "date": "14 апреля", "time": "11:00", "room": "309",
             "info": "Как устроены связи в социальных сетях."},
            {"title": "Проблема Борсука", "date": "15 апреля", "time": "13:00", "room": "315",
             "info": "История решения одной из красивейших задач геометрии."},
            {"title": "Случайные графы", "date": "16 апреля", "time": "15:00", "room": "305",
             "info": "Порядок внутри абсолютного хаоса."}
        ]
    }
}


@app.route('/')
def index(): return render_template('index.html')


@app.route('/speakers')
def speakers_page(): return render_template('speakers.html', speakers=speakers)


@app.route('/lectures/<id>')
def lectures_page(id):
    speaker = speakers.get(id)
    return render_template('lectures.html', speaker=speaker)


@app.route('/register_action', methods=['POST'])
def register():
    data = request.json
    fio = data.get('fio')
    email = data.get('email')
    lecture = data.get('lecture')

    # Ссылка, которая откроется у организатора при сканировании
    # request.host_url подставит адрес твоего сайта автоматически
    base_url = request.host_url
    checkin_url = f"{base_url}checkin?fio={urllib.parse.quote(fio)}&lecture={urllib.parse.quote(lecture)}"

    # QR-код теперь ведет на ССЫЛКУ checkin_url
    qr_link = f"https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={urllib.parse.quote(checkin_url)}"

    yandex_user = "axanadrogan@yandex.ru"
    yandex_pass = "qyyherpqwdhxifns"

    try:
        msg = MIMEMultipart()
        msg['From'] = yandex_user
        msg['To'] = email
        msg['Subject'] = f"Ваш билет: {lecture}"

        html_body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; text-align: center; background-color: #f4f4f9; padding: 20px;">
                <div style="background-color: white; padding: 40px; border-radius: 30px; border: 4px solid #ffd700; display: inline-block; max-width: 500px;">
                    <h2 style="color: #3c1361;">Электронный билет</h2>
                    <p>Здравствуйте, <b>{fio}</b>!</p>
                    <p>Лекция: <b>{lecture}</b></p>
                    <div style="margin: 25px 0;">
                        <img src="{qr_link}" style="width: 250px; border-radius: 15px; border: 1px solid #ddd;">
                    </div>
                    <p style="color: #888; font-size: 13px;">Покажите этот QR-код организатору на входе.</p>
                </div>
            </body>
        </html>
        """
        msg.attach(MIMEText(html_body, 'html'))

        with smtplib.SMTP_SSL('smtp.yandex.ru', 465, timeout=15) as server:
            server.login(yandex_user, yandex_pass)
            server.send_message(msg)

        return jsonify({"status": "success", "qr_link": qr_link})

    except Exception as e:
        print(f"❌ ОШИБКА: {str(e)}", file=sys.stderr)
        return jsonify({"status": "error", "message": str(e)}), 500


# --- НОВЫЙ ФУНКЦИОНАЛ ДЛЯ ОРГАНИЗАТОРОВ ---

@app.route('/checkin')
def checkin():
    fio = request.args.get('fio')
    lecture = request.args.get('lecture')
    time_now = datetime.datetime.now().strftime("%H:%M:%S")

    # Сохраняем в файл (автоматическая база данных)
    with open("attendance.log", "a", encoding="utf-8") as f:
        f.write(f"[{time_now}] {fio} пришел на лекцию: {lecture}\n")

    # Что увидит организатор на телефоне после сканирования
    return f"""
    <div style="text-align:center; padding:50px; font-family:sans-serif;">
        <h1 style="color:green; font-size: 50px;">✅ ПОДТВЕРЖДЕНО</h1>
        <hr>
        <p style="font-size:24px;">Участник: <b>{fio}</b></p>
        <p style="font-size:20px;">Записан на: <b>{lecture}</b></p>
        <p style="color: #666;">Данные сохранены в систему.</p>
    </div>
    """


@app.route('/admin/stats')
def stats():
    try:
        with open("attendance.log", "r", encoding="utf-8") as f:
            lines = f.readlines()
        content = "".join([f"<li>{line}</li>" for line in lines])
    except FileNotFoundError:
        content = "<li>Пока никто не пришел.</li>"

    return f"<h1>Список пришедших (Всего: {len(lines) if 'lines' in locals() else 0}):</h1><ul>{content}</ul>"


if __name__ == '__main__':
    # host='0.0.0.0' нужен, чтобы ты могла зайти на сайт с телефона по Wi-Fi
    app.run(debug=True, host='0.0.0.0')