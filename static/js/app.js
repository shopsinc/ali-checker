document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('compareForm');
    const urlInput = document.getElementById('aliexpressUrl');
    const compareBtn = document.getElementById('compareBtn');
    const loading = document.getElementById('loading');
    const results = document.getElementById('results');
    const errorMessage = document.getElementById('errorMessage');

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const url = urlInput.value.trim();

        if (!url) {
            showError('Please enter a valid AliExpress URL');
            return;
        }

        // Validate AliExpress URL
        if (!url.includes('aliexpress.com') && !url.includes('aliexpress.us')) {
            showError('Please enter a valid AliExpress product URL');
            return;
        }

        // Show loading state
        hideError();
        hideResults();
        showLoading();
        setButtonLoading(true);

        try {
            const response = await fetch('/api/compare', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ url: url })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to compare prices');
            }

            displayResults(data);

        } catch (error) {
            showError(error.message || 'An error occurred while comparing prices. Please try again.');
        } finally {
            hideLoading();
            setButtonLoading(false);
        }
    });

    function setButtonLoading(isLoading) {
        const btnText = compareBtn.querySelector('.btn-text');
        const loader = compareBtn.querySelector('.loader');

        if (isLoading) {
            btnText.style.display = 'none';
            loader.style.display = 'inline-block';
            compareBtn.disabled = true;
        } else {
            btnText.style.display = 'inline';
            loader.style.display = 'none';
            compareBtn.disabled = false;
        }
    }

    function showLoading() {
        loading.style.display = 'block';
    }

    function hideLoading() {
        loading.style.display = 'none';
    }

    function showError(message) {
        errorMessage.textContent = message;
        errorMessage.style.display = 'block';
    }

    function hideError() {
        errorMessage.style.display = 'none';
    }

    function hideResults() {
        results.style.display = 'none';
    }

    function displayResults(data) {
        // Display AliExpress product
        displayAliExpressProduct(data.aliexpress);

        // Display Amazon results
        displayAmazonProducts(data.amazon);

        // Display Walmart results
        displayWalmartProducts(data.walmart);

        // Display summary
        displaySummary(data);

        // Show results
        results.style.display = 'block';
    }

    function displayAliExpressProduct(product) {
        const container = document.getElementById('aliexpressProduct');

        if (!product || !product.title) {
            container.innerHTML = '<div class="no-results"><p>Could not extract product information</p></div>';
            return;
        }

        const price = product.price ? `$${product.price.toFixed(2)}` : 'Price not available';

        container.innerHTML = `
            <div class="product-item">
                ${product.image ? `
                    <div class="product-image">
                        <img src="${escapeHtml(product.image)}" alt="Product image" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%23eee\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext x=\\'50%25\\' y=\\'50%25\\' dominant-baseline=\\'middle\\' text-anchor=\\'middle\\' fill=\\'%23999\\'%3ENo Image%3C/text%3E%3C/svg%3E'">
                    </div>
                ` : ''}
                <div class="product-info">
                    <div class="product-title">${escapeHtml(product.title)}</div>
                    <div class="product-price">${price}</div>
                    <div class="product-meta">
                        <span class="badge" style="background: #666; color: white;">Original Source</span>
                    </div>
                </div>
            </div>
        `;
    }

    function displayAmazonProducts(amazonData) {
        const container = document.getElementById('amazonProducts');

        if (!amazonData.found || amazonData.products.length === 0) {
            container.innerHTML = `
                <div class="no-results">
                    <p>No matching products found on Amazon</p>
                    <p style="font-size: 0.9rem; color: #999;">Search query: ${escapeHtml(amazonData.search_query || 'N/A')}</p>
                </div>
            `;
            return;
        }

        const productsHtml = amazonData.products.map(product => {
            const fastDeliveryClass = product.fast_delivery ? 'fast-delivery' : '';
            const price = product.price ? `$${product.price.toFixed(2)}` : 'Price not available';

            return `
                <div class="product-item ${fastDeliveryClass}">
                    ${product.image ? `
                        <div class="product-image">
                            <img src="${escapeHtml(product.image)}" alt="Product image" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%23eee\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext x=\\'50%25\\' y=\\'50%25\\' dominant-baseline=\\'middle\\' text-anchor=\\'middle\\' fill=\\'%23999\\'%3ENo Image%3C/text%3E%3C/svg%3E'">
                        </div>
                    ` : ''}
                    <div class="product-info">
                        <div class="product-title">
                            ${product.url ? `<a href="${escapeHtml(product.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(product.title)}</a>` : escapeHtml(product.title)}
                        </div>
                        <div class="product-price">${price} ${product.free_shipping ? '+ FREE shipping' : ''}</div>
                        <div class="product-meta">
                            ${product.prime ? '<span class="badge badge-prime">Prime</span>' : ''}
                            ${product.fast_delivery && product.delivery_days ? `<span class="badge badge-delivery">${product.delivery_days}-day delivery</span>` : ''}
                            ${product.rating ? `<span class="badge badge-rating">⭐ ${product.rating}/5</span>` : ''}
                            ${product.review_count ? `<span class="badge" style="background: #f5f5f5; color: #333;">${formatNumber(product.review_count)} reviews</span>` : ''}
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        container.innerHTML = productsHtml;
    }

    function displayWalmartProducts(walmartData) {
        const container = document.getElementById('walmartProducts');

        if (!walmartData.found || walmartData.products.length === 0) {
            container.innerHTML = `
                <div class="no-results">
                    <p>No matching products found on Walmart</p>
                    <p style="font-size: 0.9rem; color: #999;">Search query: ${escapeHtml(walmartData.search_query || 'N/A')}</p>
                </div>
            `;
            return;
        }

        const productsHtml = walmartData.products.map(product => {
            const fastDeliveryClass = product.fast_delivery ? 'fast-delivery' : '';
            const price = product.price ? `$${product.price.toFixed(2)}` : 'Price not available';

            return `
                <div class="product-item ${fastDeliveryClass}">
                    ${product.image ? `
                        <div class="product-image">
                            <img src="${escapeHtml(product.image)}" alt="Product image" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=\\'http://www.w3.org/2000/svg\\' width=\\'100\\' height=\\'100\\'%3E%3Crect fill=\\'%23eee\\' width=\\'100\\' height=\\'100\\'/%3E%3Ctext x=\\'50%25\\' y=\\'50%25\\' dominant-baseline=\\'middle\\' text-anchor=\\'middle\\' fill=\\'%23999\\'%3ENo Image%3C/text%3E%3C/svg%3E'">
                        </div>
                    ` : ''}
                    <div class="product-info">
                        <div class="product-title">
                            ${product.url ? `<a href="${escapeHtml(product.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(product.title)}</a>` : escapeHtml(product.title)}
                        </div>
                        <div class="product-price">${price} ${product.free_shipping ? '+ FREE shipping' : ''}</div>
                        <div class="product-meta">
                            ${product.walmart_plus ? '<span class="badge badge-walmart">Walmart+</span>' : ''}
                            ${product.fast_delivery && product.delivery_days ? `<span class="badge badge-delivery">${product.delivery_days}-day delivery</span>` : ''}
                            ${product.rating ? `<span class="badge badge-rating">⭐ ${product.rating}/5</span>` : ''}
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        container.innerHTML = productsHtml;
    }

    function displaySummary(data) {
        const container = document.getElementById('summary');

        const aliPrice = data.aliexpress?.price || null;
        const amazonPrices = data.amazon?.products?.map(p => p.price).filter(p => p) || [];
        const walmartPrices = data.walmart?.products?.map(p => p.price).filter(p => p) || [];

        const minAmazon = amazonPrices.length > 0 ? Math.min(...amazonPrices) : null;
        const minWalmart = walmartPrices.length > 0 ? Math.min(...walmartPrices) : null;

        const prices = [
            { platform: 'AliExpress', price: aliPrice, shipping: 'Varies' },
            { platform: 'Amazon (Prime)', price: minAmazon, shipping: 'FREE' },
            { platform: 'Walmart (Walmart+)', price: minWalmart, shipping: 'FREE' }
        ].filter(item => item.price !== null);

        if (prices.length === 0) {
            container.innerHTML = '<p>No prices available for comparison</p>';
            return;
        }

        const minPrice = Math.min(...prices.map(p => p.price));

        const tableRows = prices.map(item => {
            const isBest = item.price === minPrice;
            const rowClass = isBest ? 'best-price' : '';

            return `
                <tr class="${rowClass}">
                    <td>${item.platform}</td>
                    <td>$${item.price.toFixed(2)}</td>
                    <td>${item.shipping}</td>
                    <td>${isBest ? '✓ Best Price' : ''}</td>
                </tr>
            `;
        }).join('');

        container.innerHTML = `
            <table class="summary-table">
                <thead>
                    <tr>
                        <th>Platform</th>
                        <th>Lowest Price</th>
                        <th>Shipping</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    ${tableRows}
                </tbody>
            </table>
        `;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatNumber(num) {
        if (num >= 1000000) {
            return (num / 1000000).toFixed(1) + 'M';
        }
        if (num >= 1000) {
            return (num / 1000).toFixed(1) + 'K';
        }
        return num.toString();
    }
});
