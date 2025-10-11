# blueprints/ml_routes.py

# Usuario → /ml/recommendations → SimpleTradingRecommender → HTML
#      ↓
# Base de datos → Cálculo RSI/SMA → Recomendación → Interfaz visual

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
        
        # Generar recomendaciones para los primeros 5 símbolos con [:5] 
        # o con símbolos específicos: selected_symbols = ['AAPL', 'TSLA', 'BTC-USD', 'NVDA']
        selected_symbols = ['AAPL', 'TSLA', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'QQQ',]
        for symbol in selected_symbols: 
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
        
        # Ejecutar backtest simple
        results = _run_simple_backtest(historical_data, initial_capital)
        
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

def _run_simple_backtest(data, initial_capital):
    """Backtest simple para demo"""
    # Esta es una implementación simplificada
    capital = initial_capital
    position = 0
    trades = []
    portfolio_values = [initial_capital]
    
    # Usar solo los últimos 200 datos para hacerlo más rápido
    data = data.tail(200)
    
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
                'timestamp': data.index[i].strftime('%Y-%m-%d') if hasattr(data.index[i], 'strftime') else str(data.index[i]),
                'action': 'BUY',
                'price': float(current_price),
                'shares': float(shares)
            })
        elif current_rsi > 70 and position > 0:
            # Vender
            capital = position * current_price
            profit = capital - initial_capital
            trades.append({
                'timestamp': data.index[i].strftime('%Y-%m-%d') if hasattr(data.index[i], 'strftime') else str(data.index[i]),
                'action': 'SELL', 
                'price': float(current_price),
                'shares': float(position),
                'profit': float(profit)
            })
            position = 0
        
        # Calcular valor del portfolio
        portfolio_value = capital + (position * current_price if position > 0 else 0)
        portfolio_values.append(float(portfolio_value))
    
    # Calcular métricas básicas
    total_return = (portfolio_values[-1] - initial_capital) / initial_capital
    winning_trades = [t for t in trades if 'profit' in t and t['profit'] > 0]
    win_rate = len(winning_trades) / len(trades) if trades else 0
    
    # Calcular drawdown real
    portfolio_series = pd.Series(portfolio_values)
    rolling_max = portfolio_series.expanding().max()
    drawdown = (portfolio_series - rolling_max) / rolling_max
    max_drawdown = float(drawdown.min()) if not drawdown.empty else -0.05
    
    return {
        'initial_capital': float(initial_capital),
        'final_portfolio': float(portfolio_values[-1]),
        'total_return': float(total_return),
        'annual_return': float(total_return * (252/len(data))),
        'sharpe_ratio': float(total_return / 0.1) if total_return > 0 else 0.0,
        'max_drawdown': float(max_drawdown),
        'win_rate': float(win_rate),
        'total_trades': len(trades),
        'trades': trades,
        'portfolio_values': portfolio_values
    }