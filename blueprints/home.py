from flask import Blueprint, render_template
from flask_login import login_required
from investtrade import db_pool  # Cambio: import absoluto

home_bp = Blueprint('home', __name__, template_folder='../templates', static_folder='../static')

@home_bp.route('/home')
@login_required
def home():
    return render_template('home.html', title='Inicio - InvestTrade')