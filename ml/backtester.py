# ml/backtester.py
import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib.pyplot as plt
import seaborn as sns

class Backtester:
    def __init__(self, initial_capital=10000):
        self.initial_capital = initial_capital
        self.results = {}
        
    def run_backtest(self, strategy, data, commission=0.001):
        """Ejecuta backtest de una estrategia"""
        capital = self.initial_capital
        position = 0
        trades = []
        portfolio_values = []
        
        for i in range(len(data)):
            current_data = data.iloc[:i+1]
            current_row = data.iloc[i]
            
            # Generar señal
            signal = strategy.generate_signal(current_data)
            
            # Ejecutar lógica de trading
            if signal == "BUY" and position == 0:
                # Comprar
                shares = capital / current_row['close']
                position = shares
                capital = 0
                trades.append({
                    'timestamp': current_row.name,
                    'action': 'BUY',
                    'price': current_row['close'],
                    'shares': shares
                })
                
            elif signal == "SELL" and position > 0:
                # Vender
                capital = position * current_row['close'] * (1 - commission)
                trades.append({
                    'timestamp': current_row.name,
                    'action': 'SELL',
                    'price': current_row['close'],
                    'shares': position,
                    'profit': capital - self.initial_capital
                })
                position = 0
            
            # Calcular valor portfolio
            if position > 0:
                portfolio_value = position * current_row['close']
            else:
                portfolio_value = capital
                
            portfolio_values.append(portfolio_value)
        
        # Calcular métricas
        self._calculate_metrics(portfolio_values, trades, data)
        
        return self.results
    
    def _calculate_metrics(self, portfolio_values, trades, data):
        """Calcula métricas de performance"""
        returns = pd.Series(portfolio_values).pct_change().dropna()
        
        # Métricas básicas
        total_return = (portfolio_values[-1] - self.initial_capital) / self.initial_capital
        annual_return = (1 + total_return) ** (252/len(portfolio_values)) - 1
        
        # Volatilidad
        volatility = returns.std() * np.sqrt(252)
        
        # Sharpe Ratio (asumiendo risk-free=0)
        sharpe = annual_return / volatility if volatility > 0 else 0
        
        # Drawdown
        portfolio_series = pd.Series(portfolio_values)
        rolling_max = portfolio_series.expanding().max()
        drawdown = (portfolio_series - rolling_max) / rolling_max
        max_drawdown = drawdown.min()
        
        # Métricas de trades
        winning_trades = [t for t in trades if 'profit' in t and t['profit'] > 0]
        win_rate = len(winning_trades) / len(trades) if trades else 0
        
        self.results = {
            'initial_capital': self.initial_capital,
            'final_portfolio': portfolio_values[-1],
            'total_return': total_return,
            'annual_return': annual_return,
            'volatility': volatility,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'total_trades': len(trades),
            'win_rate': win_rate,
            'trades': trades,
            'portfolio_values': portfolio_values
        }
    
    def generate_report(self):
        """Genera reporte detallado del backtest"""
        results = self.results
        
        print("=" * 50)
        print("📊 REPORTE DE BACKTESTING")
        print("=" * 50)
        print(f"Capital Inicial: ${results['initial_capital']:,.2f}")
        print(f"Valor Final: ${results['final_portfolio']:,.2f}")
        print(f"Retorno Total: {results['total_return']:.2%}")
        print(f"Retorno Anual: {results['annual_return']:.2%}")
        print(f"Volatilidad: {results['volatility']:.2%}")
        print(f"Sharpe Ratio: {results['sharpe_ratio']:.2f}")
        print(f"Max Drawdown: {results['max_drawdown']:.2%}")
        print(f"Total Trades: {results['total_trades']}")
        print(f"Win Rate: {results['win_rate']:.2%}")
        print("=" * 50)
        
        return self.results
    
    def plot_results(self, data):
        """Genera gráficos de resultados"""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        # Precio y señales
        ax1.plot(data.index, data['close'], label='Precio', linewidth=1)
        
        # Marcar trades
        buy_times = [t['timestamp'] for t in self.results['trades'] if t['action'] == 'BUY']
        sell_times = [t['timestamp'] for t in self.results['trades'] if t['action'] == 'SELL']
        
        buy_prices = [data.loc[t, 'close'] for t in buy_times if t in data.index]
        sell_prices = [data.loc[t, 'close'] for t in sell_times if t in data.index]
        
        ax1.scatter(buy_times, buy_prices, color='green', marker='^', s=100, label='Compra')
        ax1.scatter(sell_times, sell_prices, color='red', marker='v', s=100, label='Venta')
        
        ax1.set_title('Precio y Señales de Trading')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Evolución del portfolio
        ax2.plot(data.index, self.results['portfolio_values'], label='Valor Portfolio', linewidth=2)
        ax2.axhline(y=self.initial_capital, color='red', linestyle='--', label='Capital Inicial')
        ax2.set_title('Evolución del Portfolio')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        return fig