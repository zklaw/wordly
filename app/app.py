from flask import Flask, render_template, request, redirect, url_for, session
import os
import random
import webbrowser
import threading
import time
from flask_session import Session
import glob
from dotenv import load_dotenv

load_dotenv() 

app = Flask(__name__)
app.secret_key = 'key'

# Konfiguracja Flask-Session (sesje w plikach zamiast w ciasteczkach)
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = './flask_session'  # katalog na pliki sesji
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_USE_SIGNER'] = True
Session(app)

def wczytaj_slowa(plik_path):
    lista = []
    with open(plik_path, 'r', encoding='utf-8') as f:
        for linia in f:
            linia = linia.strip()
            if linia:
                czesci = linia.split('\t', maxsplit=1)
                if len(czesci) == 2:
                    lista.append(tuple(czesci))
    return lista

def clean_old_sessions(path, max_age=24*3600):
    """Usuwa pliki sesji starsze niż max_age sekund."""
    while True:
        now = time.time()   # pobiera aktualny czas w sekundach (Unix timestamp)
        for file in glob.glob(os.path.join(path, '*')):
            try:
                if os.path.isfile(file):                  # upewnia się, że to zwykły plik (nie folder)
                    mtime = os.path.getmtime(file)        # data ostatniej modyfikacji pliku
                    if now - mtime > max_age:             # jeśli plik jest starszy niż max_age sekund
                        os.remove(file)                   # usuń plik
            except Exception:
                pass
        time.sleep(3600)  # zatrzymaj się na godzinę i sprzątaj ponownie


@app.route('/start', methods=['GET', 'POST'])
def start():
    folder = os.path.join(os.getenv("ROOT_PATH"),'listy_slowek')
    pliki = [f for f in os.listdir(folder) if f.endswith('.txt')]

    if request.method == 'POST':
        wybrany = request.form.get('plik')
        if wybrany:
            session.clear()  # wyczyść starą sesję
            session['plik'] = os.path.join(folder, wybrany)
            return redirect(url_for('quiz'))

    return render_template('start.html', pliki=pliki)

@app.route('/', methods=['GET', 'POST'])
def quiz():
    sciezka = session.get('plik')
    if not sciezka or not os.path.exists(sciezka):
        return redirect(url_for('start'))
    lista = wczytaj_slowa(sciezka)

    if 'pozostale' not in session:
        random.shuffle(lista)
        session['pozostale'] = lista
        session['runda'] = 1
        session['punkty'] = 0
        session['bledne'] = []
        session['maks'] = len(lista)
        session['aktualne'] = lista[0]
        session['nowa_runda'] = False

    if session.get('nowa_runda'):
        return redirect(url_for('start_rundy'))

    pozostale = session['pozostale']
    runda = session['runda']
    punkty = session['punkty']
    maks = session['maks']

    if request.method == 'POST':
        odpowiedz = request.form['odpowiedz'].strip()
        if odpowiedz.lower() == 'exit':
            return redirect(url_for('koniec'))

        poprawna, definicja = session.get('aktualne', ('', ''))

        def uproszczona(s):
            return s.lower().strip().rstrip('.')

        if odpowiedz == poprawna:
            wynik = '✅ Poprawnie!'
            session['punkty'] += 1
            punkty = session['punkty']

        elif uproszczona(odpowiedz) == uproszczona(poprawna):
            wynik = f'⚠️ Prawie dobrze! Twoja odpowiedź: {odpowiedz}. Poprawna odpowiedź {definicja}: {poprawna}'
            session['punkty'] += 1
            punkty = session['punkty']

        else:
            wynik = f'❌ Niepoprawnie. Twoja odpowiedź: {odpowiedz}. Poprawna odpowiedż {definicja}: {poprawna}'
            bledne = session.get('bledne', [])
            bledne.append((poprawna, definicja))
            session['bledne'] = bledne

        pozostale = session['pozostale'][1:]
        session['pozostale'] = pozostale

        if not pozostale:
            if session.get('bledne'):
                nowa_runda = session['bledne']
                random.shuffle(nowa_runda)
                session['pozostale'] = nowa_runda
                session['bledne'] = []
                session['runda'] += 1
                session['nowa_runda'] = True
                session['ostatni_wynik'] = wynik  # zapisz wynik ostatniego pytania
                return render_template('quiz.html',
                                    definicja=None,
                                    wynik=wynik,
                                    indeks=maks,
                                    maks=maks,
                                    procent=int((punkty / maks) * 100),
                                    runda=runda,
                                    punkty=punkty,
                                    nowa_runda=True)
            else:
                return redirect(url_for('koniec'))
        else:
            session['aktualne'] = session['pozostale'][0]

        return render_template('quiz.html',
                               definicja=session['aktualne'][1],
                               wynik=wynik,
                               indeks=maks - len(session['pozostale']),
                               maks=maks,
                               procent = int((session['punkty'] / len(lista)) * 100),
                               runda=runda,
                               punkty=punkty)

    if 'aktualne' not in session or session['aktualne'] not in session['pozostale']:
        session['aktualne'] = session['pozostale'][0]

    return render_template('quiz.html',
                           definicja=session['aktualne'][1],
                           wynik=None,
                           indeks=maks - len(session['pozostale']),
                           maks=maks,
                           procent = int((session['punkty'] / len(lista)) * 100),
                           runda=runda,
                           punkty=punkty)

@app.route('/runda')
def start_rundy():
    runda = session.get('runda', 1)
    return render_template('start_rundy.html', runda=runda)

@app.route('/start_rundy')
def rozpocznij_runde():
    session['nowa_runda'] = False
    if session['pozostale']:
        session['aktualne'] = session['pozostale'][0]
        return redirect(url_for('quiz'))
    else:
        return redirect(url_for('koniec'))

@app.route('/koniec')
def koniec():
    punkty = session.get('punkty', 0)
    runda = session.get('runda', 1)  # bo nowa runda jest ustawiana po zakończeniu poprzedniej
    plik = session.get('plik')
    maks = len(wczytaj_slowa(plik)) if plik else 0
    session.clear()
    return render_template('koniec.html', punkty=punkty, maks=maks, runda=runda)


def open_browser():
    time.sleep(1)  # daj serwerowi czas na start
    webbrowser.open("http://127.0.0.1:5000")

if __name__ == "__main__":
    threading.Thread(target=clean_old_sessions, args=('./flask_session',), daemon=True).start()
    threading.Thread(target=open_browser).start()
    app.run(host="127.0.0.1", port=5000)

# if __name__ == '__main__':
#     app.run(host='127.0.0.1', port=5000, debug=True)

