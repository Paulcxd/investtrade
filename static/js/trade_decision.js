// trade_decision.js

document.addEventListener('DOMContentLoaded', function() {
    // Configurar fecha actual como fecha de compra por defecto
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('buy_date').value = today;
    
    // Manejar botones de símbolos
    const symbolButtons = document.querySelectorAll('.symbol-btn');
    const symbolInput = document.getElementById('symbol');
    const buyPriceInput = document.getElementById('buy_price');
    const currentPriceInput = document.getElementById('current_price');
    
    symbolButtons.forEach(button => {
        button.addEventListener('click', function() {
            const symbol = this.getAttribute('data-symbol');
            symbolInput.value = symbol;
            
            // Remover clase activa de todos los botones
            symbolButtons.forEach(btn => btn.classList.remove('active'));
            // Agregar clase activa al botón clickeado
            this.classList.add('active');
        });
    });
    
    // Auto-completar precio actual cuando se ingresa precio de compra
    buyPriceInput.addEventListener('input', function() {
        if (currentPriceInput.value === '' || currentPriceInput.value === buyPriceInput.value) {
            currentPriceInput.value = buyPriceInput.value;
        }
    });
    
    // Manejar envío del formulario - asegurar que precio actual tenga valor
    document.getElementById('decisionForm').addEventListener('submit', function(e) {
        if (symbolInput.value === '') {
            e.preventDefault();
            alert('Por favor selecciona un símbolo');
            return;
        }
        
        if (currentPriceInput.value === '') {
            currentPriceInput.value = buyPriceInput.value;
        }
    });
    
    // Permitir limpiar el precio actual si el usuario quiere un valor diferente
    currentPriceInput.addEventListener('focus', function() {
        if (this.value === buyPriceInput.value) {
            this.value = '';
        }
    });
    
    currentPriceInput.addEventListener('blur', function() {
        if (this.value === '') {
            this.value = buyPriceInput.value;
        }
    });
});