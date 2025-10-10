from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime
from math import pow
from config import db_pool

trade_decision_bp = Blueprint('trade_decision', __name__, template_folder='../templates')

@trade_decision_bp.route('/trade_decision', methods=['GET', 'POST'])
@login_required
def trade_decision():
    user_id = current_user.id
    conn = db_pool.getconn()
    cur = conn.cursor()

    if request.method == 'POST':
        symbol = request.form['symbol']
        buy_price = float(request.form['buy_price'])
        buy_date_str = request.form['buy_date']
        current_price = float(request.form['current_price'])
        current_profit = float(request.form['current_profit'])

        buy_date = datetime.strptime(buy_date_str, '%Y-%m-%d').date()
        days_held = (datetime.now().date() - buy_date).days
        if days_held == 0:
            days_held = 1  # Evitar división por cero

        # Cálculo de ganancia anualizada objetivo
        target_low = pow(1 + 0.10, days_held / 252) - 1
        target_high = pow(1 + 0.15, days_held / 252) - 1
        sell_price_low = buy_price * (1 + target_low)
        sell_price_high = buy_price * (1 + target_high)

        suggestion = "Mantener" if current_profit < target_low else "Vender (objetivo bajo alcanzado)" if current_profit < target_high else "Vender (objetivo alto alcanzado)"

        try:
            cur.execute("""
                INSERT INTO trade_decisions (user_id, symbol, buy_price, buy_date, current_price, current_profit, sell_suggestion)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (user_id, symbol, buy_price, buy_date, current_price, current_profit, suggestion))
            conn.commit()
            flash('Datos ingresados y sugerencia generada', 'success')
        except Exception as e:
            flash(f'Error: {e}', 'error')
        finally:
            cur.close()
            db_pool.putconn(conn)
        return redirect(url_for('trade_decision.trade_decision'))

    # GET: Mostrar datos
    cur.execute("SELECT * FROM trade_decisions WHERE user_id = %s ORDER BY created_at DESC LIMIT 10", (user_id,))
    decisions = cur.fetchall()
    columns = [desc[0] for desc in cur.description]
    cur.close()
    db_pool.putconn(conn)

    return render_template('trade_decision.html', decisions=decisions, columns=columns)