document.addEventListener('DOMContentLoaded', () => {
    console.log('Página de inicio cargada');
    
    // Cargar métricas y gráficos
    loadMetrics();
    loadCharts();
});

function loadMetrics() {
    fetch('/api/metrics')
        .then(response => response.json())
        .then(data => {
            // Actualizar métricas
            document.getElementById('today-profit').textContent = formatCurrency(data.today_profit);
            document.getElementById('today-profit').className = `metric-value ${data.today_profit >= 0 ? 'positive' : 'negative'}`;
            
            document.getElementById('weekly-profit').textContent = formatCurrency(data.weekly_profit);
            document.getElementById('weekly-profit').className = `metric-value ${data.weekly_profit >= 0 ? 'positive' : 'negative'}`;
            
            document.getElementById('monthly-profit').textContent = formatCurrency(data.monthly_profit);
            document.getElementById('monthly-profit').className = `metric-value ${data.monthly_profit >= 0 ? 'positive' : 'negative'}`;
        })
        .catch(error => {
            console.error('Error al cargar métricas:', error);
            document.getElementById('today-profit').textContent = 'Error';
            document.getElementById('weekly-profit').textContent = 'Error';
            document.getElementById('monthly-profit').textContent = 'Error';
        });
}

function loadCharts() {
    fetch('/api/charts')
        .then(response => response.json())
        .then(data => {
            // Gráfico de ganancias por período
            const profitCtx = document.getElementById('profitChart').getContext('2d');
            new Chart(profitCtx, {
                type: 'bar',
                data: {
                    labels: ['Hoy', 'Semana', 'Mes'],
                    datasets: [{
                        label: 'Ganancias',
                        data: [data.today_profit, data.weekly_profit, data.monthly_profit],
                        backgroundColor: [
                            'rgba(54, 162, 235, 0.5)',
                            'rgba(75, 192, 192, 0.5)',
                            'rgba(153, 102, 255, 0.5)'
                        ],
                        borderColor: [
                            'rgba(54, 162, 235, 1)',
                            'rgba(75, 192, 192, 1)',
                            'rgba(153, 102, 255, 1)'
                        ],
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
            
            // Gráfico de ganancias por empresa
            const symbolCtx = document.getElementById('symbolChart').getContext('2d');
            new Chart(symbolCtx, {
                type: 'pie',
                data: {
                    labels: data.symbol_labels,
                    datasets: [{
                        label: 'Ganancias por Empresa',
                        data: data.symbol_profits,
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.5)',
                            'rgba(54, 162, 235, 0.5)',
                            'rgba(255, 206, 86, 0.5)',
                            'rgba(75, 192, 192, 0.5)',
                            'rgba(153, 102, 255, 0.5)',
                            'rgba(255, 159, 64, 0.5)'
                        ],
                        borderColor: [
                            'rgba(255, 99, 132, 1)',
                            'rgba(54, 162, 235, 1)',
                            'rgba(255, 206, 86, 1)',
                            'rgba(75, 192, 192, 1)',
                            'rgba(153, 102, 255, 1)',
                            'rgba(255, 159, 64, 1)'
                        ],
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true
                }
            });
        })
        .catch(error => {
            console.error('Error al cargar gráficos:', error);
        });
}

function formatCurrency(value) {
    return new Intl.NumberFormat('es-ES', {
        style: 'currency',
        currency: 'EUR',
        minimumFractionDigits: 2
    }).format(value);
}