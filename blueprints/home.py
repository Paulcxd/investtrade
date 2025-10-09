from flask import Blueprint, render_template, flash
from flask_login import login_required, current_user
from ..investtrade import db_pool

home_bp = Blueprint('home', __name__, template_folder='../templates')

@home_bp.route('/home')
@login_required
def home():
    try:
        conn = db_pool.getconn()
        cur = conn.cursor()
        # Ejemplo: Obtener datos básicos del usuario
        cur.execute("SELECT username FROM users WHERE id = %s", (current_user.id,))
        user_data = cur.fetchone()
        cur.close()
        db_pool.putconn(conn)
        username = user_data[0] if user_data else current_user.username
        return render_template('home.html', username=username)
    except Exception as e:
        flash(f'Error al cargar la página de inicio: {str(e)}', 'error')
        return render_template('home.html', username=current_user.username)