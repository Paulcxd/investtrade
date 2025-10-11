# blueprints/ml_routes.py
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required
import pandas as pd
from ml.recommender import TradingRecommender
from ml.simple_recommender import SimpleTradingRecommender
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
        strategy_name = data.get('strategy', 'simple_rsi')
        symbol = data.get('symbol', 'AAPL')
        initial_capital = float(data.get('initial_capital', 10000))
        
        # Obtener datos
        db_manager = DatabaseManager()
        historical_data = db_manager.get_market_data(symbol, limit=1000)
        
        if historical_data is None or len(historical_data) < 100:
            return jsonify({'error': 'No hay suficientes datos para el símbolo seleccionado'}), 400
        
        # Por ahora usamos una estrategia simple
        # En una implementación completa, importaríamos las estrategias reales
        results = self._run_simple_backtest(historical_data, initial_capital)
        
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

def _run_simple_backtest(self, data, initial_capital):
    """Backtest simple para demo"""
    # Esta es una implementación simplificada
    capital = initial_capital
    position = 0
    trades = []
    portfolio_values = [initial_capital]
    
    for i in range(20, len(data)):
        current_price = data['close'].iloc[i]
        
        # Estrategia simple: RSI
        prices = data['close'].iloc[:i+1]
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        current_rsi = rsi.iloc[-1] if not rsi.empty and not pd.isna(rsi.iloc[-1]) else 50
        
        # Lógica de trading
        if current_rsi < 30 and position == 0:
            # Comprar
            shares = capital / current_price
            position = shares
            capital = 0
            trades.append({
                'timestamp': data.index[i],
                'action': 'BUY',
                'price': current_price,
                'shares': shares
            })
        elif current_rsi > 70 and position > 0:
            # Vender
            capital = position * current_price
            profit = capital - initial_capital
            trades.append({
                'timestamp': data.index[i],
                'action': 'SELL', 
                'price': current_price,
                'shares': position,
                'profit': profit
            })
            position = 0
        
        # Calcular valor del portfolio
        portfolio_value = capital + (position * current_price if position > 0 else 0)
        portfolio_values.append(portfolio_value)
    
    # Calcular métricas básicas
    total_return = (portfolio_values[-1] - initial_capital) / initial_capital
    winning_trades = [t for t in trades if 'profit' in t and t['profit'] > 0]
    win_rate = len(winning_trades) / len(trades) if trades else 0
    
    return {
        'initial_capital': initial_capital,
        'final_portfolio': portfolio_values[-1],
        'total_return': total_return,
        'annual_return': total_return * (252/len(data)),
        'sharpe_ratio': total_return / 0.1,  # Simplificado
        'max_drawdown': -0.05,  # Simplificado
        'win_rate': win_rate,
        'total_trades': len(trades),
        'trades': trades,
        'portfolio_values': portfolio_values
    }