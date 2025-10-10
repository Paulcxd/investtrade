// trade_decision.js

document.addEventListener('DOMContentLoaded', function() {
    // Configurar fecha actual como fecha de compra por defecto
    const today = new Date().toISOString().split('T')[0];
    const buyDateInput = document.getElementById('buy_date');
    if (buyDateInput) {
        buyDateInput.value = today;
    }
    
    // Elementos del DOM
    const symbolButtons = document.querySelectorAll('.symbol-btn');
    const symbolInput = document.getElementById('symbol');
    const buyPriceInput = document.getElementById('buy_price');
    const currentPriceInput = document.getElementById('current_price');
    const decisionForm = document.getElementById('decisionForm');
    
    // Verificar que los elementos existen
    if (!symbolInput || !buyPriceInput || !currentPriceInput || !decisionForm) {
        console.error('No se encontraron todos los elementos del formulario');
        return;
    }
    
    // DEBUG: Verificar que los botones se encuentran
    console.log('Botones de símbolos encontrados:', symbolButtons.length);
    
    // Manejar botones de símbolos
    symbolButtons.forEach(button => {
        button.addEventListener('click', function() {
            const symbol = this.getAttribute('data-symbol');
            console.log('Botón clickeado:', symbol); // DEBUG
            
            if (symbolInput) {
                symbolInput.value = symbol;
                console.log('Símbolo establecido:', symbolInput.value); // DEBUG
                
                // Remover clase activa de todos los botones
                symbolButtons.forEach(btn => btn.classList.remove('active'));
                // Agregar clase activa al botón clickeado
                this.classList.add('active');
                
                // Dar foco al siguiente campo
                if (buyPriceInput) {
                    buyPriceInput.focus();
                }
            }
        });
    });
    
    // Auto-completar precio actual cuando se ingresa precio de compra
    if (buyPriceInput && currentPriceInput) {
        buyPriceInput.addEventListener('input', function() {
            // Solo auto-completar si el campo de precio actual está vacío o tiene el mismo valor
            if (currentPriceInput.value === '' || currentPriceInput.value === this.value) {
                currentPriceInput.value = this.value;
            }
        });
        
        // También auto-completar cuando el campo pierde el foco
        buyPriceInput.addEventListener('blur', function() {
            if (this.value && (currentPriceInput.value === '' || currentPriceInput.value === this.value)) {
                currentPriceInput.value = this.value;
            }
        });
    }
    
    // Manejar envío del formulario - asegurar que precio actual tenga valor
    if (decisionForm) {
        decisionForm.addEventListener('submit', function(e) {
            console.log('Formulario enviado'); // DEBUG
            
            // Validar símbolo
            if (!symbolInput.value.trim()) {
                e.preventDefault();
                alert('Por favor ingresa o selecciona un símbolo');
                symbolInput.focus();
                return;
            }
            
            // Validar precio de compra
            if (!buyPriceInput.value || parseFloat(buyPriceInput.value) <= 0) {
                e.preventDefault();
                alert('Por favor ingresa un precio de compra válido');
                buyPriceInput.focus();
                return;
            }
            
            // Si el precio actual está vacío, usar el precio de compra
            if (!currentPriceInput.value.trim()) {
                currentPriceInput.value = buyPriceInput.value;
            }
            
            console.log('Datos a enviar:', {
                symbol: symbolInput.value,
                buy_price: buyPriceInput.value,
                current_price: currentPriceInput.value
            });
        });
    }
    
    // Permitir edición manual del símbolo
    if (symbolInput) {
        symbolInput.addEventListener('input', function() {
            // Cuando el usuario escribe manualmente, quitar la selección de botones
            symbolButtons.forEach(btn => btn.classList.remove('active'));
        });
        
        symbolInput.addEventListener('focus', function() {
            // Limpiar placeholder cuando el usuario hace focus
            if (this.value === '') {
                this.placeholder = '';
            }
        });
        
        symbolInput.addEventListener('blur', function() {
            // Restaurar placeholder si está vacío
            if (this.value === '') {
                this.placeholder = 'Ej: AAPL.US';
            }
        });
    }
    
    // Manejar el campo de precio actual
    if (currentPriceInput) {
        currentPriceInput.addEventListener('focus', function() {
            // Si tiene el mismo valor que precio de compra, limpiarlo para edición
            if (buyPriceInput && this.value === buyPriceInput.value) {
                this.value = '';
            }
        });
        
        currentPriceInput.addEventListener('blur', function() {
            // Si queda vacío, restaurar el valor del precio de compra
            if (this.value === '' && buyPriceInput && buyPriceInput.value) {
                this.value = buyPriceInput.value;
            }
        });
    }
    
    // Función para limpiar el formulario
    window.clearForm = function() {
        if (symbolInput) symbolInput.value = '';
        if (buyPriceInput) buyPriceInput.value = '';
        if (currentPriceInput) currentPriceInput.value = '';
        if (buyDateInput) buyDateInput.value = today;
        
        // Limpiar selección de botones
        symbolButtons.forEach(btn => btn.classList.remove('active'));
        
        // Dar foco al símbolo
        if (symbolInput) symbolInput.focus();
    };
    
    console.log('JavaScript de trade_decision cargado correctamente');
});