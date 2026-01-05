from flask import Flask, render_template, request, jsonify
from scrapers.aliexpress_scraper import AliExpressScraper
from scrapers.amazon_scraper import AmazonScraper
from scrapers.walmart_scraper import WalmartScraper
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/compare', methods=['POST'])
def compare_prices():
    try:
        data = request.get_json()
        aliexpress_url = data.get('url')

        if not aliexpress_url:
            return jsonify({'error': 'No URL provided'}), 400

        # Extract product info from AliExpress
        logger.info(f"Extracting product info from: {aliexpress_url}")
        ali_scraper = AliExpressScraper()
        product_info = ali_scraper.extract_product_info(aliexpress_url)

        if not product_info:
            return jsonify({'error': 'Failed to extract product information from AliExpress'}), 400

        logger.info(f"Product found: {product_info['title']}")

        # Search on Amazon
        logger.info("Searching on Amazon...")
        amazon_scraper = AmazonScraper()
        amazon_results = amazon_scraper.search_product(
            product_info['title'],
            product_info.get('keywords', [])
        )

        # Search on Walmart
        logger.info("Searching on Walmart...")
        walmart_scraper = WalmartScraper()
        walmart_results = walmart_scraper.search_product(
            product_info['title'],
            product_info.get('keywords', [])
        )

        # Prepare response
        response = {
            'aliexpress': product_info,
            'amazon': amazon_results,
            'walmart': walmart_results
        }

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error in compare_prices: {str(e)}", exc_info=True)
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
