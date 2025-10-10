from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime
from math import pow
from config import db_pool

trade_decision_bp = Blueprint('trade_decision', __name__, template_folder='../templates')

def calculate_targets(buy_price, buy_date):
    buy_price = float(buy_price)
    days_held = (datetime.now().date() - buy_date).days
    if days_held == 0:
        days_held = 1  # Evitar división por cero, antes era 252 sin contar fines de semana
    pct_low = (pow(1 + 0.10, days_held / 365) - 1) * 100
    gain_low = buy_price * (pow(1 + 0.10, days_held / 365) - 1)
    sell_price_low = buy_price + gain_low
    pct_high = (pow(1 + 0.15, days_held / 365) - 1) * 100
    gain_high = buy_price * (pow(1 + 0.15, days_held / 365) - 1)
    sell_price_high = buy_price + gain_high
    return pct_low, gain_low, sell_price_low, pct_high, gain_high, sell_price_high

@trade_decision_bp.route('/trade_decision', methods=['GET', 'POST'])
@login_required
def trade_decision():
    user_id = current_user.id
    conn = db_pool.getconn()
    cur = conn.cursor()

    if request.method == 'POST':
        if 'update_profit' in request.form:
            decision_id = int(request.form['decision_id'])
            net_profit = float(request.form['net_profit'])
            try:
                cur.execute("""
                    SELECT buy_price, buy_date FROM trade_decisions WHERE id = %s AND user_id = %s
                """, (decision_id, user_id))
                result = cur.fetchone()
                if result:
                    buy_price, buy_date = result
                    buy_price = float(buy_price)
                    current_price = buy_price + net_profit  # Recalcular Precio Actual
                    current_profit_pct = (net_profit / buy_price * 100) if buy_price != 0 else 0  # Recalcular % correctamente
                    cur.execute("""
                        UPDATE trade_decisions 
                        SET current_price = %s, current_profit = %s, updated_at = CURRENT_TIMESTAMP 
                        WHERE id = %s AND user_id = %s
                    """, (current_price, current_profit_pct, decision_id, user_id))
                    conn.commit()
                    flash('Beneficio neto actualizado y cálculos recalculados', 'success')
            except Exception as e:
                flash(f'Error: {e}', 'error')
        elif 'sell_decision' in request.form:
            decision_id = int(request.form['decision_id'])
            sell_price = float(request.form['current_price'])  # Usar Precio Actual
            profit = float(request.form['net_profit'])  # Usar Beneficio Neto $
            try:
                cur.execute("""
                    SELECT symbol, buy_price, buy_date FROM trade_decisions WHERE id = %s AND user_id = %s
                """, (decision_id, user_id))
                result = cur.fetchone()
                if result:
                    symbol, buy_price, buy_date = result
                    sell_date = datetime.now().date()
                    cur.execute("""
                        INSERT INTO trade_history (symbol, buy_price, buy_date, sell_date, sell_price, profit)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (symbol, buy_price, buy_date, sell_date, sell_price, profit))
                    cur.execute("""
                        DELETE FROM trade_decisions WHERE id = %s AND user_id = %s
                    """, (decision_id, user_id))
                    conn.commit()
                    flash('Decisión vendida y registrada en historial', 'success')
                else:
                    flash('Decisión no encontrada', 'error')
            except Exception as e:
                flash(f'Error: {e}', 'error')
        elif 'delete_decision' in request.form:
            decision_id = int(request.form['decision_id'])
            try:
                cur.execute("""
                    DELETE FROM trade_decisions WHERE id = %s AND user_id = %s
                """, (decision_id, user_id))
                conn.commit()
                flash('Decisión eliminada', 'success')
            except Exception as e:
                flash(f'Error: {e}', 'error')
        elif 'delete_history' in request.form:
            history_id = int(request.form['history_id'])
            try:
                cur.execute("""
                    DELETE FROM trade_history WHERE id = %s
                """, (history_id,))
                conn.commit()
                flash('Registro de historial eliminado', 'success')
            except Exception as e:
                flash(f'Error: {e}', 'error')
        else:
            symbol = request.form['symbol']
            buy_price = float(request.form['buy_price'])
            buy_date_str = request.form['buy_date']
            current_price = float(request.form['current_price'])
            if not current_price:  # Si está vacío
                current_price = buy_price  # Usar el mismo precio de compra
            else:
                current_price = float(current_price)

            buy_date = datetime.strptime(buy_date_str, '%Y-%m-%d').date()
            current_profit = ((current_price - buy_price) / buy_price * 100)
            pct_low, gain_low, sell_price_low, pct_high, gain_high, sell_price_high = calculate_targets(buy_price, buy_date)

            try:
                cur.execute("""
                    INSERT INTO trade_decisions (user_id, symbol, buy_price, buy_date, current_price, current_profit)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (user_id, symbol, buy_price, buy_date, current_price, current_profit))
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
        cur.execute("SELECT id, symbol, buy_price, buy_date, current_price, current_profit, TO_CHAR(updated_at, 'YYYY-MM-DD HH24:MI:SS') AS updated_at FROM trade_decisions WHERE user_id = %s ORDER BY updated_at DESC LIMIT 10", (user_id,))
        decisions = cur.fetchall()
        cur.execute("SELECT id, symbol, buy_price, buy_date, sell_date, sell_price, profit FROM trade_history ORDER BY sell_date DESC LIMIT 50")
        history = cur.fetchall()
        columns_decisions = ['Símbolo', 'Precio Compra', 'Fecha Compra', 'Beneficio Actual', 'Precio Venta Objetivo Bajo 10%', 'Ganancia Objetivo Bajo 10%', 'Porcentaje Objetivo Bajo 10%', 'Precio Venta Objetivo Alto 15%', 'Ganancia Objetivo Alto 15%', 'Porcentaje Objetivo Alto 15%', 'Última Actualización']
        columns_history = ['ID', 'Símbolo', 'Precio Compra', 'Fecha Compra', 'Fecha Venta', 'Precio Venta', 'Ganancia']
    except Exception as e:
        flash(f'Error al cargar datos: {e}', 'error')
        decisions = []
        history = []
        columns_decisions = ['Símbolo', 'Precio Compra', 'Fecha Compra', 'Beneficio Actual', 'Precio Venta Objetivo Bajo 10%', 'Ganancia Objetivo Bajo 10%', 'Porcentaje Objetivo Bajo 10%', 'Precio Venta Objetivo Alto 15%', 'Ganancia Objetivo Alto 15%', 'Porcentaje Objetivo Alto 15%', 'Última Actualización']
        columns_history = ['ID', 'Símbolo', 'Precio Compra', 'Fecha Compra', 'Fecha Venta', 'Precio Venta', 'Ganancia']
    finally:
        cur.close()
        db_pool.putconn(conn)

    # Recalcular dinámicamente para cada fila
    decisions_with_calcs = []
    for row in decisions:
        id_, symbol, buy_price, buy_date, current_price, current_profit, updated_at = row
        net_profit = current_price - buy_price  # Calcular Beneficio Neto $ desde Precio Actual
        current_profit_pct = (net_profit / buy_price * 100) if buy_price != 0 else 0  # Recalcular % correctamente
        pct_low, gain_low, sell_price_low, pct_high, gain_high, sell_price_high = calculate_targets(buy_price, buy_date)
        decisions_with_calcs.append((id_, symbol, buy_price, buy_date, net_profit, current_price, current_profit_pct, sell_price_low, gain_low, pct_low, sell_price_high, gain_high, pct_high, updated_at))

    return render_template('trade_decision.html', decisions=decisions_with_calcs, columns_decisions=columns_decisions, history=history, columns_history=columns_history)