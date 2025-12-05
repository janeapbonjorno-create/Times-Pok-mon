from flask import Flask, url_for, render_template, request, flash, session, redirect
from datetime import datetime
import json
import os
import requests

app = Flask(__name__)
app.secret_key = 'prova'

DATA_PATH = os.path.join('Model', 'Data', 'Dados.json')

def load_data():
    if not os.path.exists(DATA_PATH):
        os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
        with open(DATA_PATH, 'w', encoding='utf-8') as f:
            json.dump({"usuarios": []}, f, ensure_ascii=False, indent=4)
    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            data = {"usuarios": []}

    if "usuarios" not in data:
        data["usuarios"] = []
    return data


def save_data(data):
    with open(DATA_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def find_user(data, nome):
    for u in data['usuarios']:
        if u.get('nome') == nome:
            return u
    return None

def get_pokemon(id):

    url = f"https://pokeapi.co/api/v2/pokemon/{id}".lower()
    try:
        r = requests.get(url)
        if r.status_code != 200:
            return None

        data = r.json()

        pokemon = {
            "nome": data["name"],
            "id": data["id"],
            "sprite": data["sprites"]["front_default"],
            "tipos": [t["type"]["name"] for t in data["types"]]
        }

        return pokemon

    except Exception as e:
        print("Erro PokeAPI:", e)
        return None

@app.route('/')
def home():
    return render_template('cadastro.html')


@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        n = request.form.get('nome')
        s = request.form.get('senha')
        if n and s:
            data = load_data()
            if find_user(data, n) is None:
                novo = {
                    'nome': n,
                    'senha': s,
                    'times': [], 
                    'registro': []
                }
                data['usuarios'].append(novo)
                save_data(data)
                flash("Cadastro OK", "success")
            else:
                flash("Usuário já cadastrado", "danger")
        return redirect(url_for('home'))
    return render_template('cadastro.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        n = request.form.get('nome')
        s = request.form.get('senha')

        if n and s:
            data = load_data()
            user = find_user(data, n)

            if user is None or user.get('senha') != s:
                flash("Usuário não cadastrado ou erro de senha", "danger")
                return redirect(url_for('cadastro'))

            user['registro'].append(datetime.now().isoformat())
            save_data(data)

            session['logado'] = n
            flash("Login com sucesso", "success")
            return redirect(url_for('boasVindas'))

    return render_template('login.html')


@app.route('/logout', methods=['GET', 'POST'])
def logout():
    session['logado'] = None
    return redirect(url_for('home'))


@app.route('/boasVindas')
def boasVindas():
    if session.get('logado'):
        user = session['logado']
        data = load_data()
        user_obj = find_user(data, user)

        if not user_obj:
            session['logado'] = None
            return redirect(url_for('home'))

        return render_template(
            'home.html',
            user=user,
            times=user_obj.get('times', [])
        )
    return redirect(url_for('home'))


@app.route('/recuperarSenha', methods=['GET', 'POST'])
def recuperarSenha():
    if request.method == 'POST':
        n = request.form.get('nome')
        data = load_data()
        user = find_user(data, n)

        if user:
            user['senha'] = '123'
            save_data(data)
            flash(n + ' sua nova senha é: 123', 'success')
            return redirect(url_for('login'))

        flash("usuário não cadastrado", "danger")
        return redirect(url_for('cadastro'))

    return render_template('recuperar.html')


@app.route('/add_time', methods=['GET', 'POST'])
def add_time():
    if not session.get('logado'):
        return redirect(url_for('home'))

    user = session['logado']
    data = load_data()
    user_obj = find_user(data, user)

    if request.method == 'POST':
        nome_time = request.form.get('nome_time', '').strip()
        if not nome_time:
            flash("Nome do time não pode ser vazio", "danger")
            return redirect(url_for('add_time'))

        for t in user_obj['times']:
            if t['nome'] == nome_time:
                flash("Você já tem um time com esse nome.", "danger")
                return redirect(url_for('add_time'))

        user_obj['times'].append({
            "nome": nome_time,
            "slots": [None, None, None, None, None, None]
        })

        save_data(data)
        flash("Time criado com sucesso!", "success")
        return redirect(url_for('boasVindas'))

    return render_template('add_time.html')


@app.route('/delete_time/<nome_time>', methods=['POST'])
def delete_time(nome_time):
    if not session.get('logado'):
        return redirect(url_for('home'))

    user = session['logado']
    data = load_data()
    user_obj = find_user(data, user)

    user_obj['times'] = [t for t in user_obj['times'] if t['nome'] != nome_time]

    save_data(data)
    flash(f"Time {nome_time} removido.", "success")
    return redirect(url_for('boasVindas'))

@app.route('/voltar_times')
def voltar_times():
    if not session.get('logado'):
        return redirect(url_for('home'))
    return redirect(url_for('boasVindas'))

@app.route('/time/<nome_time>')
def ver_time(nome_time):
    if not session.get('logado'):
        return redirect(url_for('home'))

    data = load_data()
    user_obj = find_user(data, session['logado'])

    time = next((t for t in user_obj['times'] if t['nome'] == nome_time), None)
    if not time:
        flash("Time não encontrado.", "danger")
        return redirect(url_for('boasVindas'))

    return render_template("time.html", time=time)

@app.route('/pokedex/<nome_time>/<int:slot>', methods=['GET', 'POST'])
def pokedex(nome_time, slot):
    if not session.get('logado'):
        return redirect(url_for('home'))

    if request.method == 'POST':
        termo = request.form.get('busca', '').strip().lower()

        if termo:
            pokemon = get_pokemon(termo)

            if pokemon:
                data = load_data()
                user_obj = find_user(data, session['logado'])

                time = next((t for t in user_obj['times'] if t['nome'] == nome_time), None)
                if time:
                    time['slots'][slot] = pokemon
                    save_data(data)
                    flash(f"{pokemon['nome'].title()} adicionado!", "success")
                    return redirect(url_for('ver_time', nome_time=nome_time))
                else:
                    flash("Time não encontrado.", "danger")
            else:
                flash("Pokémon não encontrado.", "danger")

    return render_template("pokedex.html", nome_time=nome_time, slot=slot)


@app.route('/add_by_name/<nome_time>/<int:slot>', methods=['POST'])
def add_by_name(nome_time, slot):
    if not session.get('logado'):
        return redirect(url_for('home'))

    termo = request.form.get('busca', '').strip().lower()
    if not termo:
        flash("Digite um nome de Pokémon.", "danger")
        return redirect(url_for('ver_time', nome_time=nome_time))

    data = load_data()
    user_obj = find_user(data, session['logado'])

    time = next((t for t in user_obj['times'] if t['nome'] == nome_time), None)
    if not time:
        flash("Time não encontrado.", "danger")
        return redirect(url_for('boasVindas'))

    pkm = get_pokemon(termo)
    if not pkm:
        flash("Pokémon não encontrado!", "danger")
        return redirect(url_for('ver_time', nome_time=nome_time))

    time['slots'][slot] = pkm
    save_data(data)

    flash(f"{pkm['nome'].title()} adicionado ao time!", "success")
    return redirect(url_for('ver_time', nome_time=nome_time))



@app.route('/remover_pokemon/<nome_time>/<int:slot>')
def remover_pokemon(nome_time, slot):
    data = load_data()
    user_obj = find_user(data, session['logado'])

    time = next((t for t in user_obj['times'] if t['nome'] == nome_time), None)
    if time:
        time['slots'][slot] = None
        save_data(data)

    flash("Pokémon removido.", "success")
    return redirect(url_for('ver_time', nome_time=nome_time))

if __name__ == '__main__':
    app.run(debug=True)
