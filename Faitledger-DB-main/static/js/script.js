// ============================================
// GLOBAL STATE MANAGEMENT
// ============================================
const appState = {
    currentUser: null,
    cart: [],
    churches: [
        { id: 1, name: 'Sacred Heart Parish - Cebu City', location: 'Cebu City' },
        { id: 2, name: 'St. Joseph Parish - Mandaue', location: 'Mandaue' },
        { id: 3, name: 'Our Lady of Guadalupe - Cebu', location: 'Cebu' },
        { id: 4, name: 'Santo Niño Parish - Talisay', location: 'Talisay' }
    ],
    donations: [],
    events: [
        {
            id: 1,
            name: 'Annual Parish Festival',
            date: new Date(Date.now() + 70 * 24 * 60 * 60 * 1000),
            description: 'Join us for our annual parish celebration'
        }
    ]
};

// ============================================
// COUNTDOWN TIMER FUNCTIONALITY
// ============================================
// Create countdown elements if missing
function ensureCountdownElements() {
    // Use a container or body if container doesn't exist
    const container = document.getElementById('countdown') || document.body;
    const ids = ['days', 'hours', 'mins', 'secs'];

    ids.forEach((id, i) => {
        if (!document.getElementById(id)) {
            const span = document.createElement('span');
            span.id = id;
            span.textContent = '00';
            container.appendChild(span);
            // Add separator except for last element
            if (i < ids.length - 1) container.appendChild(document.createTextNode(' : '));
        }
    });
}

// Countdown function
function updateCountdown() {
    if (!appState.events || appState.events.length === 0) {
        console.warn('No events found in appState.');
        return;
    }

    const eventDate = new Date(appState.events[0].date).getTime();

    const countdownInterval = setInterval(() => {
        const now = new Date().getTime();
        const distance = eventDate - now;

        // Get elements
        const daysEl = document.getElementById('days');
        const hoursEl = document.getElementById('hours');
        const minsEl = document.getElementById('mins');
        const secsEl = document.getElementById('secs');

        if (!daysEl || !hoursEl || !minsEl || !secsEl) {
            console.warn('Countdown elements missing in DOM.');
            clearInterval(countdownInterval);
            return;
        }

        if (distance < 0) {
            clearInterval(countdownInterval);
            daysEl.textContent = '00';
            hoursEl.textContent = '00';
            minsEl.textContent = '00';
            secsEl.textContent = '00';
            return;
        }

        const days = Math.floor(distance / (1000 * 60 * 60 * 24));
        const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
        const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
        const seconds = Math.floor((distance % (1000 * 60)) / 1000);

        daysEl.textContent = days.toString().padStart(2, '0');
        hoursEl.textContent = hours.toString().padStart(2, '0');
        minsEl.textContent = minutes.toString().padStart(2, '0');
        secsEl.textContent = seconds.toString().padStart(2, '0');
    }, 1000);
}

// Initialize countdown safely
document.addEventListener('DOMContentLoaded', () => {
    ensureCountdownElements();
    updateCountdown();
});


// Fetch churches and populate the church select dropdown on the public donation form
async function loadChurches() {
    const sel = document.getElementById('churchSelect');
    if (!sel) return;
    try {
        const res = await fetch('/api/churches');
        if (!res.ok) return;
        const churches = await res.json();
        sel.innerHTML = '<option value="">Choose a parish...</option>';
        churches.forEach(c => {
            const opt = document.createElement('option');
            opt.value = c.church_id;
            opt.textContent = c.church_name;
            sel.appendChild(opt);
        });
    } catch (err) {
        console.error('Error loading churches:', err);
    }
}


// ============================================
// NAVIGATION FUNCTIONALITY
// ============================================
function toggleMenu() {
    const navLinks = document.getElementById('navLinks');
    const isActive = navLinks.classList.toggle('active');
    
    // Change hamburger icon to X when open
    const menuToggle = document.querySelector('.menu-toggle i');
    if (isActive) {
        menuToggle.classList.remove('fa-bars');
        menuToggle.classList.add('fa-times');
    } else {
        menuToggle.classList.remove('fa-times');
        menuToggle.classList.add('fa-bars');
    }
}

// Close mobile menu when clicking outside
document.addEventListener('click', function(event) {
    const nav = document.querySelector('.main-nav');
    const navLinks = document.getElementById('navLinks');
    const menuToggle = document.querySelector('.menu-toggle');
    
    if (!nav.contains(event.target) && navLinks.classList.contains('active')) {
        navLinks.classList.remove('active');
        menuToggle.querySelector('i').classList.remove('fa-times');
        menuToggle.querySelector('i').classList.add('fa-bars');
    }
});

// ============================================
// SCROLL FUNCTIONALITY
// ============================================
function scrollToDonate() {
    const donationSection = document.querySelector('.donation-section');
    if (donationSection) {
        donationSection.scrollIntoView({
            behavior: 'smooth',
            block: 'start'
        });
    }
}

// Add active state to navigation on scroll
function updateActiveNavigation() {
    const sections = document.querySelectorAll('section');
    const navLinks = document.querySelectorAll('.nav-links a');
    
    let current = '';   
    
    sections.forEach(section => {
        const sectionTop = section.offsetTop;
        const sectionHeight = section.clientHeight;
        if (scrollY >= (sectionTop - 200)) {
            current = section.getAttribute('id');
        }
    });
    
    navLinks.forEach(link => {
        link.classList.remove('active');
        if (link.getAttribute('href') === '#' + current) {
            link.classList.add('active');
        }
    });
}

// Add scroll effect to navigation
window.addEventListener('scroll', function() {
    const nav = document.querySelector('.main-nav');
    if (window.scrollY > 100) {
        nav.style.boxShadow = '0 5px 20px rgba(0,0,0,0.15)';
    } else {
        nav.style.boxShadow = '0 2px 5px rgba(0,0,0,0.1)';
    }
    
    updateActiveNavigation();
});

// ============================================
// PAYMENT METHOD SELECTION
// ============================================
function selectPayment(method, element) {
    document.querySelectorAll('.payment-method').forEach(el => el.classList.remove('active'));
    element.classList.add('active');
    document.getElementById('paymentMethod').value = method;

    // Visual feedback
    element.style.transform = 'scale(1.05)';
    setTimeout(() => element.style.transform = 'scale(1)', 200);
}

// ============================================
// FORM VALIDATION
// ============================================
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validatePhone(phone) {
    const re = /^[+]?[\d\s-()]+$/;
    return re.test(phone);
}



// ----------------------------
// Handle donation form submit
// ----------------------------
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('donationForm');
    if (!form) return;

    // --- Form submission ---
    form.addEventListener('submit', async (event) => {
        event.preventDefault();

        // Collect form data
        const formData = new FormData(form);
        const donationData = {
            first_name: formData.get("first_name"),
            last_name: formData.get("last_name"),
            email: formData.get("email"),
            phone: formData.get("phone"),
            church_id: formData.get("church_id"),
            donation_type: formData.get("donation_type"),
            amount: parseFloat(formData.get("amount")),
            payment_method: formData.get("payment_method")
        };

        try {
            showLoadingOverlay();

            // Send donation to backend
            const res = await fetch("/donate", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(donationData)
            });

            const result = await res.json();
            hideLoadingOverlay();

            if (result.success && result.donation) {

                const donationWithNames = result.donation;

                // Save to session state if needed
                appState.donations.push(donationWithNames);

                // Show receipt/modal
                showDonationSuccess(donationWithNames);

                // Reset form and payment UI
                form.reset();
                document.getElementById("paymentMethod").value = "";
                document.querySelectorAll(".payment-method").forEach(el =>
                    el.classList.remove("selected")
                );
            } else {
                showNotification(result.error || "Failed to save donation", "error");
            }

        } catch (err) {
            hideLoadingOverlay();
            console.error(err);
            showNotification("Error connecting to server: " + err.message, "error");
        }
    });
});

// ----------------------------
// Payment method selection
// ----------------------------
function selectPayment(method, element) {
    document.getElementById("paymentMethod").value = method;
    document.querySelectorAll(".payment-method").forEach(el => el.classList.remove("selected"));
    element.classList.add("selected");
}


// ============================================
// NOTIFICATION SYSTEM
// ============================================
function showNotification(message, type = 'info') {
    const existing = document.querySelector('.notification');
    if (existing) existing.remove();

    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas fa-${type === 'error' ? 'exclamation-circle' : type === 'success' ? 'check-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    document.body.appendChild(notification);
    setTimeout(() => {
        if (notification.parentElement) {
            notification.classList.add('notification-fade-out');
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
}

// ============================================
// LOADING OVERLAY
// ============================================
function showLoadingOverlay() {
    const overlay = document.createElement('div');
    overlay.className = 'loading-overlay';
    overlay.innerHTML = `
        <div class="loading-spinner">
            <i class="fas fa-circle-notch fa-spin"></i>
            <p>Processing your donation...</p>
        </div>
    `;
    document.body.appendChild(overlay);
}

function hideLoadingOverlay() {
    const overlay = document.querySelector('.loading-overlay');
    if (overlay) overlay.remove();
}

// ============================================
// SUCCESS MODAL
// ============================================
function showDonationSuccess(donation) {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <div class="success-icon">
                    <i class="fas fa-check-circle"></i>
                </div>
                <h2>Donation Successful!</h2>
            </div>
            <div class="modal-body">
                <p>Thank you, <strong>${donation.first_name} ${donation.last_name}</strong>, for your generous contribution!</p>
                <div class="donation-details">
                    <div class="detail-item"><span class="detail-label">Amount:</span> <span class="detail-value">₱${parseFloat(donation.amount).toFixed(2)}</span></div>
                    <div class="detail-item"><span class="detail-label">Church:</span> <span class="detail-value">${donation.church_name || "N/A"}</span></div>
                    <div class="detail-item"><span class="detail-label">Type:</span> <span class="detail-value">${donation.donation_type}</span></div>
                    <div class="detail-item"><span class="detail-label">Payment Method:</span> <span class="detail-value">${donation.payment_method.toUpperCase()}</span></div>
                    <div class="detail-item"><span class="detail-label">Transaction ID:</span> <span class="detail-value">#${donation.id || Date.now()}</span></div>
                </div>
                <p class="receipt-note">A receipt has been sent to <strong>${donation.email}</strong></p>
            </div>
            <div class="modal-footer">
                <button class="btn-modal btn-primary" onclick="closeModal()">Done</button>
                <button class="btn-modal btn-secondary" onclick="printReceipt()">Print Receipt</button>
            </div>
        </div>
    `;
    document.body.appendChild(modal);

    // Close modal when clicking outside content
    modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
}


function closeModal() {
    const modal = document.querySelector('.modal-overlay');
    if (modal) {
        modal.classList.add('modal-fade-out');
        setTimeout(() => modal.remove(), 300);
    }
}

// ============================================
// PRINT FUNCTION
// ============================================
function printReceipt() {
    const lastDonation = appState.donations[appState.donations.length - 1];
    if (!lastDonation) return;

    const printWindow = window.open('', '', 'width=600,height=800');
    printWindow.document.write(`
        <html><head><title>Donation Receipt</title></head>
        <body>
            <h1>FaithLedger</h1>
            <p>Transaction ID: #${lastDonation.id || Date.now()}</p>
            <p>Date: ${new Date(lastDonation.date || Date.now()).toLocaleString()}</p>
            <p>Donor: ${lastDonation.first_name} ${lastDonation.last_name}</p>
            <p>Email: ${lastDonation.email}</p>
            <p>Church: ${lastDonation.church_id}</p>
            <p>Type: ${lastDonation.donation_type}</p>
            <p>Payment Method: ${lastDonation.payment_method.toUpperCase()}</p>
            <p>Total: ₱${parseFloat(lastDonation.amount).toFixed(2)}</p>
        </body></html>
    `);
    printWindow.document.close();
    printWindow.print();
}

// ============================================
// ACCOUNT DROPDOWN FUNCTIONALITY
// ============================================
function toggleAccountDropdown() {
    const dropdown = document.querySelector('.account-dropdown');
    
    // Create dropdown menu if it doesn't exist
    let menu = dropdown.querySelector('.dropdown-menu');
    if (!menu) {
        menu = document.createElement('div');
        menu.className = 'dropdown-menu';
        menu.innerHTML = `
            <a href="#" onclick="showLoginModal(); return false;">
                <i class="fas fa-sign-in-alt"></i> Login
            </a>
            <a href="#" onclick="showRegisterModal(); return false;">
                <i class="fas fa-user-plus"></i> Register
            </a>
            <a href="admin-login" onclick="showDonationHistory(); return false;">
                <i class="fas fa-history"><hr></i>Admin login
            </a>
        `;
        dropdown.appendChild(menu);
    }
    
    menu.style.display = menu.style.display === 'block' ? 'none' : 'block';
}

// Close dropdown when clicking outside
document.addEventListener('click', function(event) {
    const dropdown = document.querySelector('.account-dropdown');
    const menu = dropdown?.querySelector('.dropdown-menu');
    
    if (menu && !dropdown.contains(event.target)) {
        menu.style.display = 'none';
    }
});

// ============================================
// LOGIN/REGISTER MODALS
// ============================================
function showLoginModal() {
    showNotification('Login functionality will be implemented with backend integration', 'info');
}

function showRegisterModal() {
    showNotification('Registration functionality will be implemented with backend integration', 'info');
}

// ============================================
// DONATION HISTORY
// ============================================
function showDonationHistory() {
    if (appState.donations.length === 0) {
        showNotification('No donation history found', 'info');
        return;
    }
    
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    
    const donationList = appState.donations.map(d => `
        <div class="history-item">
            <div class="history-header">
                <span class="history-id">#${d.id}</span>
                <span class="history-date">${d.date.toLocaleDateString()}</span>
            </div>
            <div class="history-details">
                <p><strong>${d.church}</strong></p>
                <p class="history-amount">₱${d.amount.toFixed(2)}</p>
            </div>
        </div>
    `).join('');
    
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>Donation History</h2>
                <button class="modal-close" onclick="closeModal()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="modal-body">
                <div class="donation-history">
                    ${donationList}
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn-modal btn-primary" onclick="closeModal()">Close</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
}

// ============================================
// READMORE EVENT FUNCTIONALITY
// ============================================
function showEventDetails() {
    const event = appState.events[0];
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>${event.name}</h2>
                <button class="modal-close" onclick="closeModal()">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="modal-body">
                <p><strong>Date:</strong> ${event.date.toLocaleDateString()}</p>
                <p><strong>Description:</strong> ${event.description}</p>
                <p>We invite all parishioners to join us for this special celebration. Your participation and support make our community stronger.</p>
            </div>
            <div class="modal-footer">
                <button class="btn-modal btn-primary" onclick="closeModal()">Close</button>
                <button class="btn-modal btn-secondary" onclick="scrollToDonate(); closeModal();">Donate to Event</button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
}

// ============================================
// SMOOTH SCROLL FOR LINKS
// ============================================
function initializeSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
                
                // Close mobile menu if open
                const navLinks = document.getElementById('navLinks');
                if (navLinks.classList.contains('active')) {
                    toggleMenu();
                }
            }
        });
    });
}

// ============================================
// INITIALIZATION ON PAGE LOAD
// ============================================
document.addEventListener('DOMContentLoaded', function() {
    // Initialize countdown timer
    updateCountdown();
    // Load churches for donation dropdown
    loadChurches();
    
    // Initialize smooth scrolling
    initializeSmoothScroll();
    
    // Add event listeners
    const accountDropdown = document.querySelector('.account-dropdown');
    if (accountDropdown) {
        accountDropdown.addEventListener('click', toggleAccountDropdown);
    }
    
    const readmoreBtn = document.querySelector('.readmore-btn');
    if (readmoreBtn) {
        readmoreBtn.addEventListener('click', showEventDetails);
    }
    
    // Add hover effects to feature cards
    document.querySelectorAll('.feature-card').forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-10px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(-5px)';
        });
    });
    
    // Log welcome message
    console.log('%cFaithLedger', 'color: #ff5555; font-size: 24px; font-weight: bold;');
    console.log('Welcome to FaithLedger - Parish Financial Management System');
    console.log('Current donations:', appState.donations);
});

// ============================================
// KEYBOARD SHORTCUTS
// ============================================
document.addEventListener('keydown', function(e) {
    // ESC to close modals
    if (e.key === 'Escape') {
        closeModal();
        const menu = document.querySelector('.dropdown-menu');
        if (menu) menu.style.display = 'none';
    }
    
    // Ctrl/Cmd + D to scroll to donate
    if ((e.ctrlKey || e.metaKey) && e.key === 'd') {
        e.preventDefault();
        scrollToDonate();
    }
});