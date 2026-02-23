// Initialize Telegram Web App
let tg = window.Telegram.WebApp;
tg.expand();

// Get user data
const user = tg.initDataUnsafe?.user;
const telegramId = user?.id;

if (!telegramId) {
    document.body.innerHTML = '<div class="max-w-md mx-auto p-5"><div class="text-center py-10 text-red-500">Please open this app from Telegram</div></div>';
}

// Tab functionality
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.add('hidden');
    });
    
    // Remove active class from all buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('bg-tg-button', 'text-tg-button-text');
        btn.classList.add('text-tg-text', 'hover:bg-gray-100');
    });
    
    // Show selected tab
    document.getElementById(tabName + '-tab').classList.remove('hidden');
    
    // Add active class to clicked button
    const activeBtn = document.getElementById(tabName + '-tab-btn');
    activeBtn.classList.remove('text-tg-text', 'hover:bg-gray-100');
    activeBtn.classList.add('bg-tg-button', 'text-tg-button-text');
    
    // Load licenses when switching to list tab
    if (tabName === 'list') {
        loadLicenses();
    }
}

// Form submission
document.getElementById('license-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const licenseData = {
        telegramId: telegramId,
        title: formData.get('title'),
        description: formData.get('description') || null,
        expireDate: formData.get('expireDate')
    };
    
    try {
        const response = await fetch('/api/licenses', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(licenseData)
        });
        
        const result = await response.json();
        
        if (response.ok) {
            // Clear form
            e.target.reset();
            
            // Show success message
            showMessage('✅ License added successfully!', 'success');
            
            // Send data back to Telegram
            tg.sendData(JSON.stringify({
                action: 'license_added',
                title: licenseData.title
            }));
            
            // Switch to list tab
            showTab('list');
        } else {
            showMessage('❌ Error: ' + result.error, 'error');
        }
    } catch (error) {
        showMessage('❌ Network error. Please try again.', 'error');
        console.error('Error:', error);
    }
});

// Load licenses
async function loadLicenses() {
    const container = document.getElementById('licenses-container');
    container.innerHTML = `
        <div class="text-center py-10 text-tg-hint">
            <div class="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-tg-button mb-4"></div>
            <p>Loading licenses...</p>
        </div>
    `;
    
    try {
        const response = await fetch(`/api/licenses/${telegramId}`);
        const licenses = await response.json();
        
        if (response.ok) {
            displayLicenses(licenses);
        } else {
            container.innerHTML = '<div class="text-center py-10 text-red-500">Error loading licenses</div>';
        }
    } catch (error) {
        container.innerHTML = '<div class="text-center py-10 text-red-500">Network error</div>';
        console.error('Error:', error);
    }
}

// Display licenses
function displayLicenses(licenses) {
    const container = document.getElementById('licenses-container');
    
    if (licenses.length === 0) {
        container.innerHTML = `
            <div class="text-center py-10">
                <div class="text-6xl mb-4">📝</div>
                <h3 class="text-lg font-semibold text-tg-text mb-2">No licenses yet</h3>
                <p class="text-tg-hint">Add your first license using the form above</p>
            </div>
        `;
        return;
    }
    
    const licensesHTML = licenses.map(license => {
        const expireDate = new Date(license.expire_date);
        const today = new Date();
        const daysLeft = Math.ceil((expireDate - today) / (1000 * 60 * 60 * 24));
        
        let statusClass = 'text-green-600 bg-green-50';
        let statusText = '✅ Active';
        let cardBorderClass = 'border-l-green-500';
        
        if (daysLeft < 0) {
            statusClass = 'text-red-600 bg-red-50';
            statusText = '❌ Expired';
            cardBorderClass = 'border-l-red-500';
        } else if (daysLeft <= 7) {
            statusClass = 'text-yellow-600 bg-yellow-50';
            statusText = `⚠️ Expires in ${daysLeft} day${daysLeft !== 1 ? 's' : ''}`;
            cardBorderClass = 'border-l-yellow-500';
        } else {
            statusText = `✅ ${daysLeft} days left`;
        }
        
        return `
            <div class="bg-tg-secondary-bg rounded-xl p-4 mb-4 border-l-4 ${cardBorderClass} shadow-sm">
                <div class="flex justify-between items-start mb-3">
                    <h3 class="text-lg font-semibold text-tg-text">${escapeHtml(license.title)}</h3>
                    <button 
                        onclick="deleteLicense(${license.id})" 
                        class="text-red-500 hover:text-red-700 hover:bg-red-50 p-2 rounded-lg transition-colors duration-200"
                        title="Delete license"
                    >
                        🗑️
                    </button>
                </div>
                
                ${license.description ? `
                    <p class="text-tg-hint text-sm mb-3">${escapeHtml(license.description)}</p>
                ` : ''}
                
                <div class="flex items-center justify-between text-sm">
                    <div class="text-tg-text">
                        📅 ${expireDate.toLocaleDateString()}
                    </div>
                    <span class="px-3 py-1 rounded-full text-xs font-medium ${statusClass}">
                        ${statusText}
                    </span>
                </div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = licensesHTML;
}

// Delete license
async function deleteLicense(licenseId) {
    if (!confirm('Are you sure you want to delete this license?')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/licenses/${licenseId}/${telegramId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (response.ok) {
            showMessage('🗑️ License deleted successfully!', 'success');
            
            // Send data back to Telegram
            tg.sendData(JSON.stringify({
                action: 'license_deleted'
            }));
            
            // Reload licenses
            loadLicenses();
        } else {
            showMessage('❌ Error: ' + result.error, 'error');
        }
    } catch (error) {
        showMessage('❌ Network error. Please try again.', 'error');
        console.error('Error:', error);
    }
}

// Show message
function showMessage(message, type) {
    // Create message element
    const messageEl = document.createElement('div');
    messageEl.textContent = message;
    
    const bgColor = type === 'success' ? 'bg-green-500' : 'bg-red-500';
    messageEl.className = `fixed top-5 left-1/2 transform -translate-x-1/2 px-5 py-3 rounded-lg text-white font-medium z-50 shadow-lg ${bgColor} transition-all duration-300`;
    
    document.body.appendChild(messageEl);
    
    // Animate in
    setTimeout(() => {
        messageEl.style.transform = 'translateX(-50%) translateY(0)';
    }, 10);
    
    // Remove after 3 seconds
    setTimeout(() => {
        messageEl.style.transform = 'translateX(-50%) translateY(-100px)';
        messageEl.style.opacity = '0';
        setTimeout(() => {
            messageEl.remove();
        }, 300);
    }, 3000);
}

// Utility function to escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Set minimum date to today
document.getElementById('expireDate').min = new Date().toISOString().split('T')[0];

// Load licenses on page load
if (telegramId) {
    loadLicenses();
}