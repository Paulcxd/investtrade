# blueprints/ml_routes.py
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required
import pandas as pd
from ml.recommender import TradingRecommender
from ml.backtester import Backtester
from strategies.moving_average_cross import MovingAverageCrossStrategy
from strategies.rsi_strategy import RSIStrategy
from config import db_pool
import json

ml_bp = Blueprint('ml', __name__, url_prefix='/ml')

@ml_bp.route('/recommendations')
@login_required
def recommendations():
    """Página de recomendaciones ML"""
    try:
        # Obtener datos históricos para entrenar
        conn = db_pool.getconn()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT date, open, high, low, close, volume 
                FROM trade_history 
                WHERE symbol = 'AAPL' 
                ORDER BY date DESC 
                LIMIT 1000
            """)
            data = cur.fetchall()
        
        if data:
            df = pd.DataFrame(data, columns=['date', 'open', 'high', 'low', 'close', 'volume'])
            df.set_index('date', inplace=True)
            
            # Entrenar modelo y generar recomendación
            recommender = TradingRecommender()
            accuracy = recommender.train(df)
            recommendation = recommender.predict(df.tail(50))
            
            return render_template('ml_recommendations.html', 
                                recommendation=recommendation,
                                accuracy=accuracy)
        else:
            flash('No hay suficientes datos para generar recomendaciones', 'warning')
            return render_template('ml_recommendations.html')
            
    except Exception as e:
        flash(f'Error generando recomendaciones: {str(e)}', 'error')
        return render_template('ml_recommendations.html')
    finally:
        db_pool.putconn(conn)

@ml_bp.route('/backtest')
@login_required
def backtest():
    """Página de backtesting"""
    return render_template('backtest.html')

@ml_bp.route('/api/run_backtest', methods=['POST'])
@login_required
def run_backtest():
    """API para ejecutar backtest"""
    try:
        data = request.get_json()
        strategy_name = data.get('strategy')
        symbol = data.get('symbol')
        initial_capital = float(data.get('initial_capital', 10000))
        
        # Obtener datos
        conn = db_pool.getconn()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT date, open, high, low, close, volume 
                FROM trade_history 
                WHERE symbol = %s 
                ORDER BY date
            """, (symbol,))
            historical_data = cur.fetchall()
        
        if not historical_data:
            return jsonify({'error': 'No hay datos para el símbolo seleccionado'}), 400
        
        df = pd.DataFrame(historical_data, columns=['date', 'open', 'high', 'low', 'close', 'volume'])
        df.set_index('date', inplace=True)
        
        # Seleccionar estrategia
        if strategy_name == 'moving_average':
            strategy = MovingAverageCrossStrategy()
        elif strategy_name == 'rsi':
            strategy = RSIStrategy()
        else:
            return jsonify({'error': 'Estrategia no válida'}), 400
        
        # Ejecutar backtest
        backtester = Backtester(initial_capital=initial_capital)
        results = backtester.run_backtest(strategy, df)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        db_pool.putconn(conn)