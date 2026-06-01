/**
 * AI Trip Planner - Main JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('AI Trip Planner application loaded');
    
    // Enable all tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Enable popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Date range validation for trip planning form
    const startDateInput = document.getElementById('start_date');
    const endDateInput = document.getElementById('end_date');
    
    if (startDateInput && endDateInput) {
        startDateInput.addEventListener('change', function() {
            if (endDateInput.value && new Date(startDateInput.value) > new Date(endDateInput.value)) {
                endDateInput.value = startDateInput.value;
            }
            endDateInput.min = startDateInput.value;
        });
        
        // Set min attribute for end date based on start date
        if (startDateInput.value) {
            endDateInput.min = startDateInput.value;
        }
    }
    
    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function (form) {
        form.addEventListener('submit', function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
    
    // Interests validation - ensure at least one interest is selected
    const interestForm = document.querySelector('form');
    const interestCheckboxes = document.querySelectorAll('input[name="interests"]');
    
    if (interestForm && interestCheckboxes.length > 0) {
        interestForm.addEventListener('submit', function(event) {
            const checked = Array.from(interestCheckboxes).some(checkbox => checkbox.checked);
            
            if (!checked) {
                event.preventDefault();
                alert('Please select at least one interest');
                return false;
            }
            
            return true;
        });
    }
    
    // Dismiss alerts automatically after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
});
