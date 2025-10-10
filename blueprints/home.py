from flask import Blueprint, render_template, flash, jsonify
from flask_login import login_required, current_user
from config import db_pool
from datetime import datetime, date, timedelta

home_bp = Blueprint('home', __name__, template_folder='../templates', static_folder='../static')

@home_bp.route('/home')
@login_required
def home():
    try:
        conn = db_pool.getconn()
        with conn.cursor() as cur:
            cur.execute("SELECT username FROM users WHERE id = %s", (current_user.id,))
            user_data = cur.fetchone()
        username = user_data[0] if user_data else current_user.username
        return render_template('home.html', title='Inicio - InvestTrade', username=username)
    except Exception as e:
        flash(f'Error al cargar la página de inicio: {str(e)}', 'error')
        return render_template('home.html', title='Inicio - InvestTrade', username=current_user.username)
    finally:
        db_pool.putconn(conn)

@home_bp.route('/api/metrics')
@login_required
def get_metrics():
    try:
        conn = db_pool.getconn()
        with conn.cursor() as cur:
            # Ganancias de hoy
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date = %s
            """, (date.today(),))
            today_profit = cur.fetchone()[0] or 0
            
            # Ganancias de la semana (últimos 7 días)
            week_start = date.today() - timedelta(days=7)
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date >= %s
            """, (week_start,))
            weekly_profit = cur.fetchone()[0] or 0
            
            # Ganancias del mes (mes actual)
            month_start = date.today().replace(day=1)
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date >= %s
            """, (month_start,))
            monthly_profit = cur.fetchone()[0] or 0
            
        return jsonify({
            'today_profit': float(today_profit),
            'weekly_profit': float(weekly_profit),
            'monthly_profit': float(monthly_profit)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db_pool.putconn(conn)

@home_bp.route('/api/charts')
@login_required
def get_charts():
    try:
        conn = db_pool.getconn()
        with conn.cursor() as cur:
            # Datos para el gráfico de períodos
            # Ganancias de hoy
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date = %s
            """, (date.today(),))
            today_profit = cur.fetchone()[0] or 0
            
            # Ganancias de la semana (últimos 7 días)
            week_start = date.today() - timedelta(days=7)
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date >= %s
            """, (week_start,))
            weekly_profit = cur.fetchone()[0] or 0
            
            # Ganancias del mes (mes actual)
            month_start = date.today().replace(day=1)
            cur.execute("""
                SELECT COALESCE(SUM(profit), 0) 
                FROM trade_history 
                WHERE sell_date >= %s
            """, (month_start,))
            monthly_profit = cur.fetchone()[0] or 0
            
            # Datos para el gráfico de empresas
            cur.execute("""
                SELECT symbol, COALESCE(SUM(profit), 0) as total_profit
                FROM trade_history
                WHERE sell_date IS NOT NULL
                GROUP BY symbol
                ORDER BY total_profit DESC
            """)
            symbol_data = cur.fetchall()
            
            symbol_labels = [row[0] for row in symbol_data]
            symbol_profits = [float(row[1]) for row in symbol_data]
            
        return jsonify({
            'today_profit': float(today_profit),
            'weekly_profit': float(weekly_profit),
            'monthly_profit': float(monthly_profit),
            'symbol_labels': symbol_labels,
            'symbol_profits': symbol_profits
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db_pool.putconn(conn)