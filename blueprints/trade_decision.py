from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime
from math import pow
from config import db_pool

trade_decision_bp = Blueprint('trade_decision', __name__, template_folder='../templates')

def calculate_targets(buy_price, buy_date):
    days_held = (datetime.now().date() - buy_date).days
    if days_held == 0:
        days_held = 1  # Evitar división por cero
    target_low = buy_price + (buy_price * (pow(1 + 0.10, days_held / 252) - 1))
    target_high = buy_price + (buy_price * (pow(1 + 0.15, days_held / 252) - 1))
    return target_low, target_high

@trade_decision_bp.route('/trade_decision', methods=['GET', 'POST'])
@login_required
def trade_decision():
    user_id = current_user.id
    conn = db_pool.getconn()
    cur = conn.cursor()

    if request.method == 'POST':
        if 'update_price' in request.form:
            decision_id = int(request.form['decision_id'])
            new_price = float(request.form['current_price'])  # Aseguramos que sea float
            try:
                cur.execute("""
                    SELECT buy_price, buy_date FROM trade_decisions WHERE id = %s AND user_id = %s
                """, (decision_id, user_id))
                result = cur.fetchone()
                if result:
                    buy_price, buy_date = result
                    buy_price = float(buy_price)  # Convertimos a float
                    current_profit = ((new_price - buy_price) / buy_price * 100)
                    target_sell_low, target_sell_high = calculate_targets(buy_price, buy_date)
                    cur.execute("""
                        UPDATE trade_decisions 
                        SET current_price = %s, current_profit = %s, target_sell_low = %s, target_sell_high = %s, updated_at = CURRENT_TIMESTAMP 
                        WHERE id = %s AND user_id = %s
                    """, (new_price, current_profit, target_sell_low, target_sell_high, decision_id, user_id))
                    conn.commit()
                    flash('Precio actualizado y cálculos recalculados', 'success')
                else:
                    flash('Decisión no encontrada', 'error')
            except Exception as e:
                flash(f'Error: {e}', 'error')
            finally:
                cur.close()
                db_pool.putconn(conn)
        else:
            symbol = request.form['symbol']
            buy_price = float(request.form['buy_price'])  # Aseguramos que sea float
            buy_date_str = request.form['buy_date']
            current_price = float(request.form['current_price'])  # Aseguramos que sea float

            buy_date = datetime.strptime(buy_date_str, '%Y-%m-%d').date()
            current_profit = ((current_price - buy_price) / buy_price * 100)
            target_sell_low, target_sell_high = calculate_targets(buy_price, buy_date)

            try:
                cur.execute("""
                    INSERT INTO trade_decisions (user_id, symbol, buy_price, buy_date, current_price, current_profit, target_sell_low, target_sell_high)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (user_id, symbol, buy_price, buy_date, current_price, current_profit, target_sell_low, target_sell_high))
                conn.commit()
                flash('Datos ingresados', 'success')
            except Exception as e:
                flash(f'Error: {e}', 'error')
            finally:
                cur.close()
                db_pool.putconn(conn)
        return redirect(url_for('trade_decision.trade_decision'))

    # GET: Mostrar datos
    try:
        cur.execute("SELECT id, symbol, buy_price, buy_date, current_price, target_sell_low, target_sell_high, current_profit, TO_CHAR(updated_at, 'YYYY-MM-DD HH24:MI:SS') AS updated_at FROM trade_decisions WHERE user_id = %s ORDER BY updated_at DESC LIMIT 10", (user_id,))
        decisions = cur.fetchall()
        columns = ['Símbolo', 'Precio Compra', 'Fecha Compra', 'Precio Actual', 'Precio Venta Objetivo Bajo 10%', 'Precio Venta Objetivo Alto 15%', 'Beneficio Actual (%)', 'Última Actualización']
    except Exception as e:
        flash(f'Error al cargar datos: {e}', 'error')
        decisions = []
        columns = ['Símbolo', 'Precio Compra', 'Fecha Compra', 'Precio Actual', 'Precio Venta Objetivo Bajo 10%', 'Precio Venta Objetivo Alto 15%', 'Beneficio Actual (%)', 'Última Actualización']
    finally:
        cur.close()
        db_pool.putconn(conn)

    return render_template('trade_decision.html', decisions=decisions, columns=columns)