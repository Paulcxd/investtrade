# blueprints/ml_routes.py
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required
import pandas as pd
from ml.recommender import TradingRecommender
from ml.simple_recommender import SimpleTradingRecommender
from ml.backtester import Backtester
from strategies.moving_average_cross import MovingAverageCrossStrategy
from strategies.rsi_strategy import RSIStrategy
from data_sources.database_manager import DatabaseManager
import json

ml_bp = Blueprint('ml', __name__, url_prefix='/ml')

@ml_bp.route('/recommendations')
@login_required
def recommendations():
    """Página de recomendaciones ML"""
    try:
        db_manager = DatabaseManager()
        symbols = db_manager.get_available_symbols()
        
        # Usar el recomendador simple por defecto (más estable)
        recommender = SimpleTradingRecommender()
        recommendations_list = []
        
        # Generar recomendaciones para los primeros 5 símbolos
        for symbol in symbols[:5]:
            try:
                rec = recommender.get_recommendation(symbol)
                recommendations_list.append(rec)
            except Exception as e:
                recommendations_list.append({
                    "symbol": symbol,
                    "signal": "ERROR",
                    "confidence": 0,
                    "reason": f"Error: {str(e)}",
                    "method": "SIMPLE"
                })
        
        return render_template('ml_recommendations.html', 
                             recommendations=recommendations_list,
                             symbols=symbols)
        
    except Exception as e:
        flash(f'Error generando recomendaciones: {str(e)}', 'error')
        return render_template('ml_recommendations.html')

@ml_bp.route('/backtest')
@login_required
def backtest():
    """Página de backtesting"""
    db_manager = DatabaseManager()
    symbols = db_manager.get_available_symbols()
    return render_template('backtest.html', symbols=symbols)

@ml_bp.route('/api/recommendation/<symbol>')
@login_required
def get_recommendation(symbol):
    """API para obtener recomendación de un símbolo"""
    try:
        recommender = SimpleTradingRecommender()
        recommendation = recommender.get_recommendation(symbol)
        return jsonify(recommendation)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@ml_bp.route('/api/run_backtest', methods=['POST'])
@login_required
def run_backtest():
    """API para ejecutar backtest"""
    try:
        data = request.get_json()
        strategy_name = data.get('strategy', 'moving_average')
        symbol = data.get('symbol', 'AAPL')
        initial_capital = float(data.get('initial_capital', 10000))
        
        # Obtener datos
        db_manager = DatabaseManager()
        historical_data = db_manager.get_market_data(symbol, limit=1000)
        
        if historical_data is None or len(historical_data) < 100:
            return jsonify({'error': 'No hay suficientes datos para el símbolo seleccionado'}), 400
        
        # Seleccionar estrategia
        if strategy_name == 'moving_average':
            strategy = MovingAverageCrossStrategy()
        elif strategy_name == 'rsi':
            strategy = RSIStrategy()
        else:
            strategy = MovingAverageCrossStrategy()
        
        # Ejecutar backtest
        backtester = Backtester(initial_capital=initial_capital)
        results = backtester.run_backtest(strategy, historical_data)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ml_bp.route('/api/update_market_data')
@login_required
def update_market_data():
    """API para actualizar datos de mercado"""
    try:
        from data_sources.external_data import MarketDataFetcher
        fetcher = MarketDataFetcher()
        result = fetcher.update_all_market_data()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500