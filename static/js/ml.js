// static/js/ml.js
document.addEventListener('DOMContentLoaded', function() {
    // Refresh recommendations
    document.getElementById('refreshBtn').addEventListener('click', refreshRecommendations);
    
    // Update market data
    document.getElementById('updateDataBtn').addEventListener('click', updateMarketData);
    
    // Modal functionality
    initializeModal();
});

async function refreshRecommendations() {
    const loading = document.getElementById('loading');
    const grid = document.getElementById('recommendationsGrid');
    
    loading.style.display = 'block';
    grid.style.opacity = '0.5';
    
    try {
        // Reload the page to get fresh recommendations
        location.reload();
    } catch (error) {
        console.error('Error refreshing recommendations:', error);
        alert('Error al actualizar recomendaciones');
    } finally {
        loading.style.display = 'none';
        grid.style.opacity = '1';
    }
}

async function updateMarketData() {
    const btn = document.getElementById('updateDataBtn');
    const originalText = btn.textContent;
    
    btn.textContent = '⏳ Actualizando...';
    btn.disabled = true;
    
    try {
        const response = await fetch('/ml/api/update_market_data');
        const result = await response.json();
        
        if (response.ok) {
            alert(`✅ Datos actualizados: ${result.total_downloaded} símbolos procesados`);
            refreshRecommendations();
        } else {
            alert('❌ Error actualizando datos: ' + result.error);
        }
    } catch (error) {
        console.error('Error updating market data:', error);
        alert('Error de conexión al actualizar datos');
    } finally {
        btn.textContent = originalText;
        btn.disabled = false;
    }
}

function analyzeSymbol(symbol) {
    const modal = document.getElementById('analysisModal');
    const modalSymbol = document.getElementById('modalSymbol');
    const analysisContent = document.getElementById('analysisContent');
    
    modalSymbol.textContent = `Análisis: ${symbol}`;
    analysisContent.innerHTML = `
        <div class="loading-state">
            <div class="loading-spinner"></div>
            <p>Cargando análisis para ${symbol}...</p>
        </div>
    `;
    
    modal.style.display = 'block';
    
    // Simulate analysis loading
    setTimeout(() => {
        analysisContent.innerHTML = `
            <div class="analysis-result">
                <h4>Análisis Técnico de ${symbol}</h4>
                <div class="analysis-metrics">
                    <div class="metric">
                        <span class="label">RSI:</span>
                        <span class="value">45.2</span>
                    </div>
                    <div class="metric">
                        <span class="label">MACD:</span>
                        <span class="value positive">+2.34</span>
                    </div>
                    <div class="metric">
                        <span class="label">Volatilidad:</span>
                        <span class="value">18.5%</span>
                    </div>
                    <div class="metric">
                        <span class="label">Tendencia:</span>
                        <span class="value positive">Alcista</span>
                    </div>
                </div>
                <div class="analysis-summary">
                    <p><strong>Resumen:</strong> ${symbol} muestra señales mixtas. El RSI está en zona neutral, 
                    mientras que el MACD indica momentum positivo. Considerar posición con stop-loss.</p>
                </div>
            </div>
        `;
    }, 1500);
}

function createTrade(symbol, action) {
    if (confirm(`¿Crear orden de ${action === 'buy' ? 'COMPRA' : 'VENTA'} para ${symbol}?`)) {
        // Redirect to trade decision page with pre-filled data
        window.location.href = `/trade_decision?symbol=${symbol}&action=${action}`;
    }
}

function initializeModal() {
    const modal = document.getElementById('analysisModal');
    const closeBtn = document.querySelector('.close');
    
    closeBtn.addEventListener('click', () => {
        modal.style.display = 'none';
    });
    
    window.addEventListener('click', (event) => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    });
}