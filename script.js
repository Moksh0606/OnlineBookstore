// DOM Elements
const bookCards = document.querySelectorAll('.book-card');
const filterForm = document.getElementById('filter-form');
const previewBtns = document.querySelectorAll('.preview-btn');
const addToCartBtns = document.querySelectorAll('.add-to-cart');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Animate book cards on page load
    bookCards.forEach((card, index) => {
        setTimeout(() => {
            card.classList.add('fade-in');
        }, index * 100);
    });
    
    // Preview functionality
    previewBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            const bookId = btn.getAttribute('data-book-id');
            showBookPreview(bookId);
        });
    });
    
    // Add to cart functionality
    const addToCartForms = document.querySelectorAll('.add-to-cart-form');
    addToCartForms.forEach(form => {
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            
            const formData = new FormData(form);
            
            fetch(form.action, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    // Update cart count
                    const cartCountElement = document.getElementById('cart-count');
                    if (cartCountElement) {
                        cartCountElement.textContent = data.cart_count;
                    }
                    
                    // Show notification
                    showNotification('Book added to cart!', 'success');
                } else {
                    showNotification(data.message || 'Failed to add book to cart', 'error');
                }
            })
            .catch(error => {
                console.error('Error adding to cart:', error);
                showNotification('Error adding to cart', 'error');
            });
        });
    });
    
    // Handle wishlist buttons
    const wishlistButtons = document.querySelectorAll('.wishlist-btn');
    wishlistButtons.forEach(button => {
        button.addEventListener('click', () => {
            const bookId = button.getAttribute('data-book-id');
            
            fetch(`/add_to_wishlist/${bookId}`, {
                method: 'POST',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error('Network response was not ok');
                }
                return response.json();
            })
            .then(data => {
                if (data.success) {
                    // Update wishlist count
                    const wishlistCountElement = document.getElementById('wishlist-count');
                    if (wishlistCountElement) {
                        wishlistCountElement.textContent = data.wishlist_count;
                    }
                    
                    // Update button text and icon
                    if (data.in_wishlist) {
                        button.innerHTML = '<i class="fas fa-heart"></i> Remove from Wishlist';
                        button.classList.add('active');
                    } else {
                        button.innerHTML = '<i class="far fa-heart"></i> Add to Wishlist';
                        button.classList.remove('active');
                    }
                    
                    // Show notification
                    showNotification(data.message, 'success');
                } else {
                    showNotification(data.message || 'Failed to update wishlist', 'error');
                }
            })
            .catch(error => {
                console.error('Error updating wishlist:', error);
                showNotification('Error updating wishlist', 'error');
            });
        });
    });
    
    // Filter form submission
    if (filterForm) {
        filterForm.addEventListener('submit', (e) => {
            e.preventDefault();
            applyFilters();
        });
    }
    
    // Payment method selection
    const paymentMethods = document.querySelectorAll('input[name="payment-method"]');
    paymentMethods.forEach(method => {
        method.addEventListener('change', (e) => {
            const paymentType = e.target.value;
            showPaymentDetails(paymentType);
        });
    });
    
    // Recommendation quiz
    const startQuizBtn = document.getElementById('start-quiz');
    if (startQuizBtn) {
        startQuizBtn.addEventListener('click', startRecommendationQuiz);
    }
    
    // Tab functionality
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.getAttribute('data-tab');
            openTab(tabId);
        });
    });
    
    // Rating input
    const ratingStars = document.querySelectorAll('.rating-input i');
    ratingStars.forEach((star, index) => {
        star.addEventListener('click', () => {
            setRating(index);
        });
    });
    
    // Quantity controls
    const decreaseBtns = document.querySelectorAll('.quantity-btn.decrease');
    const increaseBtns = document.querySelectorAll('.quantity-btn.increase');
    
    decreaseBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.nextElementSibling;
            if (input.value > 1) {
                input.value = parseInt(input.value) - 1;
                // Submit the form to update the cart
                input.closest('form').dispatchEvent(new Event('submit'));
            }
        });
    });
    
    increaseBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const input = btn.previousElementSibling;
            input.value = parseInt(input.value) + 1;
            // Submit the form to update the cart
            input.closest('form').dispatchEvent(new Event('submit'));
        });
    });
    
    // Loyalty points input
    const usePointsInput = document.getElementById('use-points');
    if (usePointsInput) {
        usePointsInput.addEventListener('input', updatePointsDiscount);
    }
    
    // Update cart and wishlist counts
    updateCartCount();
    updateWishlistCount();
});

// Update cart count
function updateCartCount() {
    if (!document.getElementById('cart-count')) return;
    
    fetch('/cart')
        .then(response => response.text())
        .then(html => {
            // Parse the HTML to get the cart count
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const cartItems = doc.querySelectorAll('.cart-table tbody tr');
            const cartCount = cartItems.length;
            
            // Update the cart count in the header
            const cartCountElement = document.getElementById('cart-count');
            if (cartCountElement) {
                cartCountElement.textContent = cartCount;
            }
        })
        .catch(error => console.error('Error updating cart count:', error));
}

// Update wishlist count
function updateWishlistCount() {
    if (!document.getElementById('wishlist-count')) return;
    
    fetch('/wishlist')
        .then(response => response.text())
        .then(html => {
            // Parse the HTML to get the wishlist count
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const wishlistItems = doc.querySelectorAll('.books-grid .book-card');
            const wishlistCount = wishlistItems.length;
            
            // Update the wishlist count in the header
            const wishlistCountElement = document.getElementById('wishlist-count');
            if (wishlistCountElement) {
                wishlistCountElement.textContent = wishlistCount;
            }
        })
        .catch(error => console.error('Error updating wishlist count:', error));
}

// Show book preview modal
function showBookPreview(bookId) {
    // In a real app, this would fetch book details
    const modal = document.createElement('div');
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <span class="close-btn">&times;</span>
            <h2>Book Preview</h2>
            <div class="preview-content">
                <p>This is a preview of the book. In a real application, this would show actual book content.</p>
                <p>Lorem ipsum dolor sit amet, consectetur adipiscing elit. Nullam auctor, nisl eget ultricies tincidunt, nisl nisl aliquam nisl, eget ultricies nisl nisl eget nisl.</p>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
    
    // Close modal
    modal.querySelector('.close-btn').addEventListener('click', () => {
        modal.remove();
    });
    
    // Close modal when clicking outside
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.remove();
        }
    });
}

// Apply filters
function applyFilters() {
    const genre = document.getElementById('genre-filter').value;
    const author = document.getElementById('author-filter').value;
    const minPrice = document.getElementById('min-price').value;
    const maxPrice = document.getElementById('max-price').value;
    
    // In a real app, this would filter the books
    console.log('Applying filters:', { genre, author, minPrice, maxPrice });
    
    // For demo purposes, just reload the page with query parameters
    const params = new URLSearchParams();
    if (genre) params.append('genre', genre);
    if (author) params.append('author', author);
    if (minPrice) params.append('min_price', minPrice);
    if (maxPrice) params.append('max_price', maxPrice);
    
    const queryString = params.toString();
    const newUrl = queryString ? `${window.location.pathname}?${queryString}` : window.location.pathname;
    
    window.location.href = newUrl;
}

// Show payment details based on selected method
function showPaymentDetails(paymentType) {
    const paymentDetails = document.getElementById('payment-details');
    
    if (paymentType === 'card') {
        showCardPaymentForm();
    } else if (paymentType === 'upi') {
        showUPIQRCode();
    } else if (paymentType === 'cod') {
        paymentDetails.innerHTML = `
            <div class="cod-info">
                <h3>Cash on Delivery</h3>
                <p>Pay with cash when your order arrives.</p>
                <p>Please keep the exact amount ready for a smooth delivery experience.</p>
            </div>
        `;
    }
}

// Show card payment form
function showCardPaymentForm() {
    const cardForm = document.createElement('div');
    cardForm.className = 'payment-form';
    cardForm.innerHTML = `
        <h3>Enter Card Details</h3>
        <div class="form-group">
            <label for="card-number">Card Number</label>
            <input type="text" id="card-number" placeholder="1234 5678 9012 3456">
        </div>
        <div class="form-row">
            <div class="form-group">
                <label for="expiry">Expiry Date</label>
                <input type="text" id="expiry" placeholder="MM/YY">
            </div>
            <div class="form-group">
                <label for="cvv">CVV</label>
                <input type="text" id="cvv" placeholder="123">
            </div>
        </div>
        <div class="form-group">
            <label for="card-name">Name on Card</label>
            <input type="text" id="card-name" placeholder="John Doe">
        </div>
    `;
    
    document.getElementById('payment-details').innerHTML = '';
    document.getElementById('payment-details').appendChild(cardForm);
}

// Show UPI QR Code
function showUPIQRCode() {
    // Fetch the QR code with the actual total amount
    fetch('/generate_upi_qr')
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                showNotification(data.error, 'error');
                return;
            }
            
            const qrCode = document.createElement('div');
            qrCode.className = 'qr-code';
            qrCode.innerHTML = `
                <h3>Scan QR Code to Pay</h3>
                <div class="qr-image">
                    <img src="data:image/png;base64,${data.qr_code}" alt="UPI QR Code">
                </div>
                <p><strong>Total Amount: $${data.total.toFixed(2)}</strong></p>
                <p>Scan with any UPI app to complete payment</p>
            `;
            
            document.getElementById('payment-details').innerHTML = '';
            document.getElementById('payment-details').appendChild(qrCode);
        })
        .catch(error => {
            console.error('Error generating QR code:', error);
            showNotification('Error generating QR code', 'error');
        });
}

// Recommendation quiz
function startRecommendationQuiz() {
    const quizModal = document.createElement('div');
    quizModal.className = 'modal';
    quizModal.innerHTML = `
        <div class="modal-content">
            <span class="close-btn">&times;</span>
            <h2>Personalized Recommendations</h2>
            <div class="quiz-container">
                <div class="quiz-question">
                    <h3>What genres do you enjoy reading?</h3>
                    <div class="quiz-options">
                        <label><input type="checkbox" name="genre" value="fiction"> Fiction</label>
                        <label><input type="checkbox" name="genre" value="mystery"> Mystery</label>
                        <label><input type="checkbox" name="genre" value="romance"> Romance</label>
                        <label><input type="checkbox" name="genre" value="scifi"> Science Fiction</label>
                        <label><input type="checkbox" name="genre" value="fantasy"> Fantasy</label>
                        <label><input type="checkbox" name="genre" value="nonfiction"> Non-Fiction</label>
                    </div>
                </div>
                <div class="quiz-question">
                    <h3>Who are your favorite authors?</h3>
                    <div class="quiz-options">
                        <input type="text" placeholder="Enter author names separated by commas">
                    </div>
                </div>
                <div class="quiz-question">
                    <h3>What's your preferred price range?</h3>
                    <div class="quiz-options">
                        <label><input type="radio" name="price" value="0-10"> Under $10</label>
                        <label><input type="radio" name="price" value="10-20"> $10 - $20</label>
                        <label><input type="radio" name="price" value="20-30"> $20 - $30</label>
                        <label><input type="radio" name="price" value="30+"> Over $30</label>
                    </div>
                </div>
                <button class="btn" id="get-recommendations">Get Recommendations</button>
            </div>
        </div>
    `;
    document.body.appendChild(quizModal);
    
    // Close modal
    quizModal.querySelector('.close-btn').addEventListener('click', () => {
        quizModal.remove();
    });
    
    // Get recommendations
    document.getElementById('get-recommendations').addEventListener('click', () => {
        // In a real app, this would process the quiz answers and show recommendations
        quizModal.querySelector('.quiz-container').innerHTML = `
            <h3>Your Personalized Recommendations</h3>
            <div class="books-grid">
                <div class="book-card">
                    <div class="book-img">
                        <img src="https://via.placeholder.com/200x300" alt="Book Cover">
                    </div>
                    <div class="book-info">
                        <h3>Recommended Book 1</h3>
                        <p class="author">Author Name</p>
                        <p class="price">$15.99</p>
                        <div class="rating">
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star-half-alt"></i>
                        </div>
                        <a href="#" class="btn">View Details</a>
                    </div>
                </div>
                <div class="book-card">
                    <div class="book-img">
                        <img src="https://via.placeholder.com/200x300" alt="Book Cover">
                    </div>
                    <div class="book-info">
                        <h3>Recommended Book 2</h3>
                        <p class="author">Author Name</p>
                        <p class="price">$12.50</p>
                        <div class="rating">
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="fas fa-star"></i>
                            <i class="far fa-star"></i>
                        </div>
                        <a href="#" class="btn">View Details</a>
                    </div>
                </div>
            </div>
        `;
    });
}

// Tab functionality
function openTab(tabId) {
    // Hide all tab content
    const tabContents = document.querySelectorAll('.tab-content');
    tabContents.forEach(content => {
        content.classList.remove('active');
    });
    
    // Remove active class from all tab buttons
    const tabBtns = document.querySelectorAll('.tab-btn');
    tabBtns.forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab content
    document.getElementById(tabId).classList.add('active');
    
    // Add active class to the button that opened the tab
    document.querySelector(`[data-tab="${tabId}"]`).classList.add('active');
}

// Rating input
function setRating(rating) {
    const stars = document.querySelectorAll('.rating-input i');
    stars.forEach((star, index) => {
        if (index <= rating) {
            star.classList.remove('far');
            star.classList.add('fas');
        } else {
            star.classList.remove('fas');
            star.classList.add('far');
        }
    });
}

// Update cart
function updateCart() {
    // In a real app, this would update the cart total
    console.log('Cart updated');
}

// Update points discount
function updatePointsDiscount() {
    const pointsInput = document.getElementById('use-points');
    const pointsDiscount = document.getElementById('points-discount');
    const finalTotal = document.getElementById('final-total');
    
    if (pointsInput && pointsDiscount && finalTotal) {
        const points = parseInt(pointsInput.value) || 0;
        const discount = points / 100;
        pointsDiscount.textContent = `$${discount.toFixed(2)}`;
        
        // In a real app, this would calculate the actual final total
        const currentTotal = 50.70; // Example total
        const newTotal = currentTotal - discount;
        finalTotal.textContent = `$${newTotal.toFixed(2)}`;
    }
}

// Show notification
function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    // Animate notification
    setTimeout(() => {
        notification.classList.add('show');
    }, 10);
    
    // Remove notification after 3 seconds
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}