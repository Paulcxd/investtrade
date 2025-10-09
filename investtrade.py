from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user
import psycopg2
from psycopg2 import pool
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
from blueprints.home import home_bp
from blueprints.data import data_bp

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
secret_key = os.getenv('SECRET_KEY')
if not secret_key:
    raise ValueError("SECRET_KEY no está configurado en .env")
app.config['SECRET_KEY'] = secret_key

# Registrar Blueprints
app.register_blueprint(home_bp)
app.register_blueprint(data_bp)

# Configurar el pool de conexiones a PostgreSQL
try:
    db_pool = psycopg2.pool.SimpleConnectionPool(
        1, 20,
        dbname="investtrade",
        user="paulcxx",
        password=os.getenv('DATABASE_URL').split(':')[2].split('@')[0],
        host="localhost",
        port="5432"
    )
except Exception as e:
    print(f"Error al conectar a la base de datos: {e}")
    raise

# Configurar Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Modelo de usuario
class User(UserMixin):
    def __init__(self, id, username, email):
        self.id = id
        self.username = username
        self.email = email

@login_manager.user_loader
def load_user(user_id):
    conn = db_pool.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, username, email FROM users WHERE id = %s", (user_id,))
            user = cur.fetchone()
            if user:
                return User(user[0], user[1], user[2])
            return None
    except Exception as e:
        print(f"Error en load_user: {e}")
        return None
    finally:
        db_pool.putconn(conn)

@app.route('/')
def index():
    return redirect(url_for('home.home'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    print("Accediendo a /login")  # Para depuración
    if request.method == 'POST':
        print("Procesando POST")  # Para depuración
        username = request.form['username']
        password = request.form['password']
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT id, username, email, password_hash FROM users WHERE username = %s", (username,))
                user = cur.fetchone()
                print(f"Usuario encontrado: {user}")  # Para depuración
                if user and check_password_hash(user[3], password):
                    user_obj = User(user[0], user[1], user[2])
                    login_user(user_obj)
                    return redirect(url_for('home.home'))
                else:
                    flash('Usuario o contraseña incorrectos', 'error')
        except Exception as e:
            print(f"Error en login: {e}")  # Para depuración
            flash(f'Error: {e}', 'error')
        finally:
            db_pool.putconn(conn)
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        conn = db_pool.getconn()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT username FROM users WHERE username = %s OR email = %s", (username, email))
                if cur.fetchone():
                    flash('El usuario o correo ya existe', 'error')
                else:
                    password_hash = generate_password_hash(password)
                    cur.execute(
                        "INSERT INTO users (username, password_hash, email) VALUES (%s, %s, %s)",
                        (username, password_hash, email)
                    )
                    conn.commit()
                    flash('Registro exitoso, por favor inicia sesión', 'success')
                    return redirect(url_for('login'))
        except Exception as e:
            print(f"Error en register: {e}")  # Para depuración
            flash(f'Error: {e}', 'error')
        finally:
            db_pool.putconn(conn)
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5003, debug=True)