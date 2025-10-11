// static/js/backtest.js
document.addEventListener('DOMContentLoaded', function() {
    document.getElementById('runBacktestBtn').addEventListener('click', runBacktest);
    document.getElementById('exportResultsBtn').addEventListener('click', exportResults);
});

async function runBacktest() {
    const btn = document.getElementById('runBacktestBtn');
    const loading = document.getElementById('backtestLoading');
    const resultsSection = document.getElementById('resultsSection');
    
    const strategy = document.getElementById('strategySelect').value;
    const symbol = document.getElementById('symbolSelect').value;
    const capital = document.getElementById('capitalInput').value;
    const period = document.getElementById('periodSelect').value;
    
    // Show loading
    btn.disabled = true;
    loading.style.display = 'block';
    resultsSection.style.display = 'none';
    
    try {
        const response = await fetch('/ml/api/run_backtest', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                strategy: strategy,
                symbol: symbol,
                initial_capital: parseFloat(capital),
                period: parseInt(period)
            })
        });
        
        const results = await response.json();
        
        if (response.ok) {
            displayBacktestResults(results);
            resultsSection.style.display = 'block';
        } else {
            alert('Error en backtest: ' + results.error);
        }
    } catch (error) {
        console.error('Backtest error:', error);
        alert('Error de conexión al ejecutar backtest');
    } finally {
        btn.disabled = false;
        loading.style.display = 'none';
    }
}

function displayBacktestResults(results) {
    // Update metrics
    document.getElementById('totalReturn').textContent = 
        (results.total_return * 100).toFixed(2) + '%';
    document.getElementById('annualReturn').textContent = 
        (results.annual_return * 100).toFixed(2) + '%';
    document.getElementById('sharpeRatio').textContent = 
        results.sharpe_ratio.toFixed(2);
    document.getElementById('maxDrawdown').textContent = 
        (results.max_drawdown * 100).toFixed(2) + '%';
    document.getElementById('winRate').textContent = 
        (results.win_rate * 100).toFixed(1) + '%';
    document.getElementById('totalTrades').textContent = 
        results.total_trades;
    
    // Style metrics based on performance
    styleMetric('totalReturn', results.total_return);
    styleMetric('annualReturn', results.annual_return);
    styleMetric('sharpeRatio', results.sharpe_ratio);
    styleMetric('maxDrawdown', -results.max_drawdown); // Negative because drawdown is bad
    
    // Create charts
    createPortfolioChart(results);
    createDrawdownChart(results);
    
    // Populate trades table
    populateTradesTable(results.trades);
}

function styleMetric(metricId, value) {
    const element = document.getElementById(metricId);
    element.className = 'metric-value';
    
    if (value > 0) {
        element.classList.add('positive');
    } else if (value < 0) {
        element.classList.add('negative');
    }
}

function createPortfolioChart(results) {
    const ctx = document.getElementById('portfolioChart').getContext('2d');
    
    // Simple chart for demo - in real implementation, use actual portfolio values
    new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun'],
            datasets: [{
                label: 'Valor Portfolio',
                data: [10000, 10500, 9800, 11000, 11500, 12000],
                borderColor: '#10b981',
                backgroundColor: 'rgba(16, 185, 129, 0.1)',
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Evolución del Portfolio'
                }
            }
        }
    });
}

function createDrawdownChart(results) {
    const ctx = document.getElementById('drawdownChart').getContext('2d');
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun'],
            datasets: [{
                label: 'Drawdown %',
                data: [-2, -5, -8, -4, -3, -1],
                backgroundColor: '#ef4444',
                borderColor: '#dc2626',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Drawdown Histórico'
                }
            }
        }
    });
}

function populateTradesTable(trades) {
    const tbody = document.getElementById('tradesTableBody');
    tbody.innerHTML = '';
    
    if (!trades || trades.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center">No hay trades en este período</td></tr>';
        return;
    }
    
    trades.forEach(trade => {
        const row = document.createElement('tr');
        
        // Calculate return percentage if profit is available
        const returnPct = trade.profit ? ((trade.profit / 10000) * 100).toFixed(2) : 'N/A';
        const returnClass = trade.profit > 0 ? 'positive' : trade.profit < 0 ? 'negative' : '';
        
        row.innerHTML = `
            <td>${new Date(trade.timestamp).toLocaleDateString()}</td>
            <td><span class="signal-badge ${trade.action.toLowerCase()}">${trade.action}</span></td>
            <td>$${trade.price?.toFixed(2) || 'N/A'}</td>
            <td>${trade.shares?.toFixed(4) || 'N/A'}</td>
            <td class="${returnClass}">${trade.profit ? '$' + trade.profit.toFixed(2) : 'N/A'}</td>
            <td class="${returnClass}">${returnPct}%</td>
        `;
        
        tbody.appendChild(row);
    });
}

function exportResults() {
    alert('Funcionalidad de exportación en desarrollo...');
    // In real implementation, this would download a CSV or PDF report
}