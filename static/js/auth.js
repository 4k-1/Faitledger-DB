// ============================================
// PASSWORD VISIBILITY TOGGLE
// ============================================
function togglePassword(fieldId = 'password') {
    const field = document.getElementById(fieldId);
    const button = field.parentElement.querySelector('.toggle-password');
    const icon = button.querySelector('i');
    
    if (field.type === 'password') {
        field.type = 'text';
        icon.classList.remove('fa-eye');
        icon.classList.add('fa-eye-slash');
    } else {
        field.type = 'password';
        icon.classList.remove('fa-eye-slash');
        icon.classList.add('fa-eye');
    }
}

// ============================================
// PASSWORD STRENGTH CHECKER
// ============================================
function checkPasswordStrength(password) {
    const strengthBar = document.getElementById('passwordStrength');
    if (!strengthBar) return;
    
    let strength = 0;
    
    // Length check
    if (password.length >= 8) strength++;
    if (password.length >= 12) strength++;
    
    // Character variety checks
    if (/[a-z]/.test(password)) strength++;
    if (/[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[^a-zA-Z0-9]/.test(password)) strength++;
    
    // Update strength bar
    strengthBar.className = 'password-strength';
    if (strength >= 5) {
        strengthBar.classList.add('strong');
    } else if (strength >= 3) {
        strengthBar.classList.add('medium');
    } else if (strength >= 1) {
        strengthBar.classList.add('weak');
    }
}

// Add event listener for password strength
document.addEventListener('DOMContentLoaded', function() {
    const passwordField = document.getElementById('password');
    if (passwordField && document.getElementById('passwordStrength')) {
        passwordField.addEventListener('input', function() {
            checkPasswordStrength(this.value);
        });
    }
});

// ============================================
// LOGIN HANDLER
// ============================================
function handleLogin(event) {
    event.preventDefault();
    
    const form = event.target;
    const email = form.email.value.trim();
    const password = form.password.value;
    const remember = form.remember?.checked || false;
    
    // Basic validation
    if (!validateEmail(email)) {
        showAlert('Please enter a valid email address', 'error');
        return;
    }
    
    if (password.length < 6) {
        showAlert('Password must be at least 6 characters', 'error');
        return;
    }
    
    // Show loading
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Signing in...';
    submitBtn.disabled = true;
    
    // Simulate API call
    setTimeout(() => {
        // Store user data
        const userData = {
            email: email,
            name: 'John Doe',
            role: 'parishioner',
            loginTime: new Date().toISOString()
        };
        
        if (remember) {
            localStorage.setItem('faithledger_user', JSON.stringify(userData));
        } else {
            sessionStorage.setItem('faithledger_user', JSON.stringify(userData));
        }
        
        // Redirect to dashboard
        showAlert('Login successful! Redirecting...', 'success');
            setTimeout(() => {
                window.location.href = "{{ url_for('admin_dashboard') }}";
        }, 1000);

    }, 1500);
}

// ============================================
// REGISTER HANDLER
// ============================================
function handleRegister(event) {
    event.preventDefault();
    
    const form = event.target;
    const firstName = form.firstName.value.trim();
    const lastName = form.lastName.value.trim();
    const email = form.email.value.trim();
    const phone = form.phone.value.trim();
    const church = form.church.value;
    const password = form.password.value;
    const confirmPassword = form.confirmPassword.value;
    const terms = form.terms.checked;
    
    // Validation
    if (!firstName || !lastName) {
        showAlert('Please enter your full name', 'error');
        return;
    }
    
    if (!validateEmail(email)) {
        showAlert('Please enter a valid email address', 'error');
        return;
    }
    
    if (!validatePhone(phone)) {
        showAlert('Please enter a valid phone number', 'error');
        return;
    }
    
    if (!church) {
        showAlert('Please select your home parish', 'error');
        return;
    }
    
    if (password.length < 8) {
        showAlert('Password must be at least 8 characters', 'error');
        return;
    }
    
    if (password !== confirmPassword) {
        showAlert('Passwords do not match', 'error');
        return;
    }
    
    if (!terms) {
        showAlert('Please accept the Terms of Service', 'error');
        return;
    }
    
    // Show loading
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Creating account...';
    submitBtn.disabled = true;
    
    // Simulate API call
    setTimeout(() => {
        // Store user data
        const userData = {
            firstName: firstName,
            lastName: lastName,
            email: email,
            phone: phone,
            church: church,
            role: 'parishioner',
            registrationTime: new Date().toISOString()
        };
        
        localStorage.setItem('faithledger_user', JSON.stringify(userData));
        
        // Show success and redirect
        showAlert('Account created successfully! Redirecting to login...', 'success');
        setTimeout(() => {
            window.location.href = 'login.html';
        }, 1500);
    }, 1500);
}

// ============================================
// ADMIN LOGIN HANDLER
// ============================================
function handleAdminLogin(event) {
    event.preventDefault();
    
    const form = event.target;
    const username = form.username.value.trim();
    const password = form.password.value;
    const role = form.role.value;
    const church = form.church.value;
    
    // Validation
    if (!username) {
        showAlert('Please enter your username', 'error');
        return;
    }
    
    if (!password) {
        showAlert('Please enter your password', 'error');
        return;
    }
    
    if (!role) {
        showAlert('Please select your role', 'error');
        return;
    }
    
    if (!church) {
        showAlert('Please select your church assignment', 'error');
        return;
    }
    
    // Demo credentials check
    if (username !== 'admin' || password !== 'admin123') {
        showAlert('Invalid credentials. Demo: username=admin, password=admin123', 'error');
        return;
    }
    
    // Show loading
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Verifying...';
    submitBtn.disabled = true;
    
    // Simulate API call
    setTimeout(() => {
        // Store admin data
        const adminData = {
            username: username,
            role: role,
            church: church,
            isAdmin: true,
            loginTime: new Date().toISOString()
        };

        localStorage.setItem('faithledger_admin', JSON.stringify(adminData));
        
        // Redirect to admin dashboard
        showAlert('Access granted! Redirecting...', 'success');
        setTimeout(() => {
            window.location.href = dashboardURL  ;
        }, 1000);   
    }, 1500);
}

// ============================================
// GOOGLE LOGIN
// ============================================
function googleLogin() {
    showAlert('Google Sign-In will be implemented with OAuth 2.0', 'info');
}

// ============================================
// VALIDATION FUNCTIONS
// ============================================
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validatePhone(phone) {
    const re = /^[+]?[\d\s-()]+$/;
    return phone.length >= 10 && re.test(phone);
}

// ============================================
// ALERT SYSTEM
// ============================================
function showAlert(message, type = 'info') {
    // Remove existing alerts
    const existing = document.querySelector('.auth-alert');
    if (existing) {
        existing.remove();
    }
    
    const alert = document.createElement('div');
    alert.className = `auth-alert auth-alert-${type}`;
    alert.innerHTML = `
        <i class="fas fa-${type === 'error' ? 'exclamation-circle' : type === 'success' ? 'check-circle' : 'info-circle'}"></i>
        <span>${message}</span>
        <button onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    document.body.appendChild(alert);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (alert.parentElement) {
            alert.style.animation = 'slideOut 0.3s ease-out';
            setTimeout(() => alert.remove(), 300);
        }
    }, 5000);
}

// Add alert styles dynamically
const style = document.createElement('style');
style.textContent = `
    .auth-alert {
        position: fixed;
        top: 20px;
        right: 20px;
        background: white;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 5px 20px rgba(0,0,0,0.2);
        display: flex;
        align-items: center;
        gap: 12px;
        z-index: 10000;
        animation: slideIn 0.3s ease-out;
        max-width: 400px;
    }
    
    .auth-alert i:first-child {
        font-size: 20px;
    }
    
    .auth-alert span {
        flex: 1;
        font-size: 14px;
    }
    
    .auth-alert button {
        background: none;
        border: none;
        color: #999;
        cursor: pointer;
        padding: 5px;
        font-size: 14px;
    }
    
    .auth-alert-error {
        border-left: 4px solid #f44336;
    }
    
    .auth-alert-error i:first-child {
        color: #f44336;
    }
    
    .auth-alert-success {
        border-left: 4px solid #4caf50;
    }
    
    .auth-alert-success i:first-child {
        color: #4caf50;
    }
    
    .auth-alert-info {
        border-left: 4px solid #2196f3;
    }
    
    .auth-alert-info i:first-child {
        color: #2196f3;
    }
    
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);