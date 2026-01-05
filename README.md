# AliExpress Price Comparison Tool

A web application that compares AliExpress product prices with equivalent items on Amazon and Walmart, including shipping costs.

## Features

- 🔍 **Smart Product Matching**: Extracts product information from AliExpress URLs and finds similar items on Amazon and Walmart
- 💰 **Price Comparison**: Shows lowest prices across all three platforms
- 📦 **Shipping Calculation**: Assumes Amazon Prime and Walmart+ membership for free shipping
- ⚡ **Fast Delivery Priority**: Prioritizes items with 3-day or faster delivery
- 🎨 **Clean Interface**: Modern, responsive web interface for easy comparison

## Requirements

- Python 3.8+
- pip (Python package installer)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ali-checker
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

1. Start the Flask application:
```bash
python app.py
```

2. Open your web browser and navigate to:
```
http://localhost:5000
```

3. Paste an AliExpress product URL into the search box and click "Compare Prices"

4. View the results showing:
   - Original AliExpress product details
   - Top matching Amazon products (with Prime shipping)
   - Top matching Walmart products (with Walmart+ shipping)
   - Price comparison summary highlighting the best deal

## How It Works

### 1. AliExpress Product Extraction
- Parses the provided AliExpress URL
- Extracts product title, price, image, and keywords
- Uses multiple extraction methods (JSON-LD, HTML parsing) for reliability

### 2. Amazon Search
- Searches Amazon using product keywords
- Filters results to show only Prime-eligible items
- Prioritizes items with fast delivery (3 days or less)
- Extracts pricing, ratings, and delivery information

### 3. Walmart Search
- Searches Walmart using product keywords
- Filters for Walmart+ compatible items with free shipping
- Prioritizes fast delivery options
- Extracts pricing and availability information

### 4. Comparison
- Displays all results side-by-side
- Highlights items with fast delivery (green border)
- Shows a summary table with the best price across platforms
- Assumes free shipping for Prime and Walmart+ members

## Project Structure

```
ali-checker/
├── app.py                      # Flask application main file
├── requirements.txt            # Python dependencies
├── scrapers/                   # Web scraping modules
│   ├── __init__.py
│   ├── aliexpress_scraper.py  # AliExpress product parser
│   ├── amazon_scraper.py      # Amazon search and scraper
│   └── walmart_scraper.py     # Walmart search and scraper
├── templates/                  # HTML templates
│   └── index.html             # Main page template
└── static/                     # Static assets
    ├── css/
    │   └── style.css          # Stylesheet
    └── js/
        └── app.js             # Frontend JavaScript
```

## Technical Details

### Technologies Used
- **Backend**: Flask (Python web framework)
- **Scraping**: BeautifulSoup4, lxml, requests
- **Frontend**: Vanilla JavaScript, HTML5, CSS3

### Scraping Approach
- Uses HTTP requests with proper headers to avoid blocking
- Implements multiple parsing strategies for reliability
- Graceful fallbacks when data extraction fails
- Respects rate limits and website policies

### Filtering Logic
- **Amazon**: Only shows Prime-eligible items with free shipping
- **Walmart**: Prioritizes Walmart+ items with free shipping
- **Delivery**: Items with ≤3 days delivery are highlighted and prioritized
- **Results**: Limited to top 5 matches per platform for clarity

## Limitations

1. **Web Scraping**: Results depend on website structure; may break if sites update their HTML
2. **Rate Limiting**: Excessive requests may be blocked by target websites
3. **Geographic Restrictions**: Prices and availability vary by region
4. **Dynamic Content**: Some products may not be fully captured if loaded via JavaScript
5. **Accuracy**: Product matching is keyword-based and may not always find exact equivalents

## Troubleshooting

### Products Not Found
- Try using a different AliExpress URL
- Some products may not have equivalents on Amazon/Walmart
- Check that the URL is a valid AliExpress product page

### Connection Errors
- Ensure you have a stable internet connection
- Target websites may be temporarily blocking requests
- Try again after a few minutes

### Installation Issues
- Ensure Python 3.8+ is installed: `python --version`
- Update pip: `pip install --upgrade pip`
- Install dependencies one by one if batch install fails

## Future Enhancements

- [ ] Add support for more e-commerce platforms (eBay, Target, etc.)
- [ ] Implement caching to reduce redundant searches
- [ ] Add API support for programmatic access
- [ ] Include historical price tracking
- [ ] Add product review comparison
- [ ] Implement user accounts for saved searches
- [ ] Add browser extension for quick comparisons

## Disclaimer

This tool is for educational and personal use only. Please respect the terms of service of AliExpress, Amazon, and Walmart. The developers are not responsible for any misuse of this tool or violations of website policies.

Price and availability information is subject to change. Always verify prices and shipping costs on the actual retailer websites before making a purchase.

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
