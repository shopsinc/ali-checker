import requests
from bs4 import BeautifulSoup
import json
import re
import logging

logger = logging.getLogger(__name__)

class AliExpressScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

    def extract_product_info(self, url):
        """
        Extract product information from AliExpress URL
        Returns dict with title, price, image, and keywords
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Try to extract product data from JSON-LD
            product_data = self._extract_from_json_ld(soup)
            if product_data:
                return product_data

            # Fallback: Try to extract from page structure
            product_data = self._extract_from_html(soup, url)
            return product_data

        except Exception as e:
            logger.error(f"Error extracting AliExpress product: {str(e)}")
            return None

    def _extract_from_json_ld(self, soup):
        """Extract product info from JSON-LD structured data"""
        try:
            scripts = soup.find_all('script', type='application/ld+json')
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and data.get('@type') == 'Product':
                        return self._parse_json_ld_product(data)
                except json.JSONDecodeError:
                    continue
        except Exception as e:
            logger.debug(f"Error extracting JSON-LD: {str(e)}")
        return None

    def _parse_json_ld_product(self, data):
        """Parse product data from JSON-LD format"""
        product_info = {
            'title': data.get('name', ''),
            'price': None,
            'currency': 'USD',
            'image': data.get('image', [''])[0] if isinstance(data.get('image'), list) else data.get('image', ''),
            'keywords': []
        }

        # Extract price
        if 'offers' in data:
            offers = data['offers']
            if isinstance(offers, dict):
                product_info['price'] = float(offers.get('price', 0))
                product_info['currency'] = offers.get('priceCurrency', 'USD')

        # Extract keywords from title
        product_info['keywords'] = self._extract_keywords(product_info['title'])

        return product_info

    def _extract_from_html(self, soup, url):
        """Fallback: Extract product info from HTML structure"""
        product_info = {
            'title': '',
            'price': None,
            'currency': 'USD',
            'image': '',
            'url': url,
            'keywords': []
        }

        # Try various selectors for title
        title_selectors = [
            'h1.product-title-text',
            'h1[class*="title"]',
            'h1',
            'meta[property="og:title"]',
            'title'
        ]

        for selector in title_selectors:
            if selector.startswith('meta'):
                element = soup.select_one(selector)
                if element and element.get('content'):
                    product_info['title'] = element['content']
                    break
            else:
                element = soup.select_one(selector)
                if element and element.get_text(strip=True):
                    product_info['title'] = element.get_text(strip=True)
                    break

        # Extract price from various possible locations
        price_text = self._find_price_in_html(soup)
        if price_text:
            product_info['price'] = price_text

        # Extract image
        img_selectors = [
            'meta[property="og:image"]',
            'img.magnifier-image',
            'img[class*="product"]'
        ]

        for selector in img_selectors:
            if selector.startswith('meta'):
                element = soup.select_one(selector)
                if element and element.get('content'):
                    product_info['image'] = element['content']
                    break
            else:
                element = soup.select_one(selector)
                if element and element.get('src'):
                    product_info['image'] = element['src']
                    break

        # Extract keywords
        product_info['keywords'] = self._extract_keywords(product_info['title'])

        return product_info if product_info['title'] else None

    def _find_price_in_html(self, soup):
        """Try to find price in HTML"""
        # Look for price in meta tags
        price_meta = soup.select_one('meta[property="og:price:amount"]')
        if price_meta and price_meta.get('content'):
            try:
                return float(price_meta['content'])
            except ValueError:
                pass

        # Look for price in common price elements
        price_patterns = [
            r'\$[\d,]+\.?\d*',
            r'US \$[\d,]+\.?\d*',
            r'[\d,]+\.?\d*'
        ]

        price_elements = soup.find_all(['span', 'div', 'strong'], class_=re.compile(r'price|cost|amount', re.I))
        for element in price_elements:
            text = element.get_text(strip=True)
            for pattern in price_patterns:
                match = re.search(pattern, text)
                if match:
                    price_str = match.group().replace('$', '').replace('US', '').replace(',', '').strip()
                    try:
                        return float(price_str)
                    except ValueError:
                        continue

        return None

    def _extract_keywords(self, title):
        """Extract searchable keywords from product title"""
        if not title:
            return []

        # Remove common words and clean the title
        stop_words = {
            'for', 'and', 'the', 'with', 'from', 'new', 'hot', 'sale',
            'free', 'shipping', 'wholesale', 'dropshipping', 'aliexpress'
        }

        # Split and clean words
        words = re.findall(r'\b\w+\b', title.lower())
        keywords = [word for word in words if word not in stop_words and len(word) > 2]

        # Return unique keywords, limit to first 10
        seen = set()
        unique_keywords = []
        for keyword in keywords:
            if keyword not in seen:
                seen.add(keyword)
                unique_keywords.append(keyword)

        return unique_keywords[:10]
