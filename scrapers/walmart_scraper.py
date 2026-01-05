import requests
from bs4 import BeautifulSoup
import re
import logging
from urllib.parse import quote_plus
import json

logger = logging.getLogger(__name__)

class WalmartScraper:
    def __init__(self):
        self.base_url = "https://www.walmart.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

    def search_product(self, product_title, keywords=None):
        """
        Search for product on Walmart
        Returns list of matching products with Walmart+ shipping
        """
        try:
            # Create search query
            search_query = self._create_search_query(product_title, keywords)
            search_url = f"{self.base_url}/search?q={quote_plus(search_query)}"

            logger.info(f"Walmart search URL: {search_url}")

            response = requests.get(search_url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Try to extract from JSON data embedded in page
            products = self._extract_from_json_data(soup)

            # Fallback to HTML parsing if JSON extraction fails
            if not products:
                products = self._extract_from_html(soup)

            # Filter for Walmart+ and fast delivery
            filtered_products = self._filter_products(products)

            return {
                'found': len(filtered_products) > 0,
                'count': len(filtered_products),
                'products': filtered_products[:5],  # Return top 5 matches
                'search_query': search_query
            }

        except Exception as e:
            logger.error(f"Error searching Walmart: {str(e)}")
            return {
                'found': False,
                'count': 0,
                'products': [],
                'error': str(e)
            }

    def _create_search_query(self, title, keywords):
        """Create optimized search query from title and keywords"""
        if keywords and len(keywords) > 0:
            return ' '.join(keywords[:5])
        return title[:100]

    def _extract_from_json_data(self, soup):
        """Try to extract product data from embedded JSON"""
        products = []

        try:
            # Look for JSON data in script tags
            scripts = soup.find_all('script', type='application/json')
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    # Navigate through Walmart's data structure
                    if isinstance(data, dict):
                        products_data = self._find_products_in_json(data)
                        if products_data:
                            products.extend(products_data)
                except (json.JSONDecodeError, AttributeError):
                    continue
        except Exception as e:
            logger.debug(f"Error extracting from JSON: {str(e)}")

        return products[:10]  # Limit to first 10 results

    def _find_products_in_json(self, data, depth=0, max_depth=5):
        """Recursively search for product data in JSON structure"""
        if depth > max_depth:
            return []

        products = []

        if isinstance(data, dict):
            # Look for product-like structures
            if 'name' in data and 'price' in data:
                product = self._parse_json_product(data)
                if product:
                    products.append(product)

            # Recursively search nested structures
            for value in data.values():
                if isinstance(value, (dict, list)):
                    products.extend(self._find_products_in_json(value, depth + 1, max_depth))

        elif isinstance(data, list):
            for item in data:
                if isinstance(item, (dict, list)):
                    products.extend(self._find_products_in_json(item, depth + 1, max_depth))

        return products

    def _parse_json_product(self, data):
        """Parse product from JSON structure"""
        product = {
            'title': '',
            'price': None,
            'currency': 'USD',
            'url': '',
            'image': '',
            'walmart_plus': False,
            'delivery_days': None,
            'free_shipping': False,
            'rating': None,
            'review_count': 0
        }

        try:
            product['title'] = data.get('name', '')

            # Extract price
            price_data = data.get('price', {})
            if isinstance(price_data, dict):
                product['price'] = float(price_data.get('amount', 0)) if price_data.get('amount') else None
            elif isinstance(price_data, (int, float)):
                product['price'] = float(price_data)

            # Extract URL
            if 'url' in data:
                product['url'] = self.base_url + data['url'] if not data['url'].startswith('http') else data['url']

            # Extract image
            if 'image' in data:
                product['image'] = data['image'] if isinstance(data['image'], str) else data['image'].get('src', '')

            # Check for shipping info
            shipping = data.get('shipping', {})
            if isinstance(shipping, dict):
                product['free_shipping'] = shipping.get('freeShipping', False)

            # Extract rating
            if 'rating' in data:
                product['rating'] = float(data['rating'])

            return product if product['title'] and product['price'] else None

        except Exception as e:
            logger.debug(f"Error parsing JSON product: {str(e)}")
            return None

    def _extract_from_html(self, soup):
        """Fallback: Extract products from HTML structure"""
        products = []

        # Find product cards
        product_cards = soup.find_all('div', {'data-item-id': True})

        for card in product_cards[:10]:
            try:
                product = self._parse_product_card(card)
                if product:
                    products.append(product)
            except Exception as e:
                logger.debug(f"Error parsing product card: {str(e)}")
                continue

        return products

    def _parse_product_card(self, card):
        """Parse individual product card from HTML"""
        product = {
            'title': '',
            'price': None,
            'currency': 'USD',
            'url': '',
            'image': '',
            'walmart_plus': False,
            'delivery_days': None,
            'free_shipping': False,
            'rating': None,
            'review_count': 0
        }

        # Extract title
        title_element = card.find('span', class_=re.compile(r'.*product.*name.*', re.I))
        if not title_element:
            title_element = card.find('a', {'link-identifier': True})

        if title_element:
            product['title'] = title_element.get_text(strip=True)
            link = title_element.find('a') if title_element.name != 'a' else title_element
            if link and link.get('href'):
                product['url'] = self.base_url + link['href'] if not link['href'].startswith('http') else link['href']

        # Extract price
        price_element = card.find('div', class_=re.compile(r'.*price.*', re.I))
        if not price_element:
            price_element = card.find('span', class_=re.compile(r'.*price.*', re.I))

        if price_element:
            price_text = price_element.get_text(strip=True)
            price_match = re.search(r'\$?([\d,]+\.?\d*)', price_text)
            if price_match:
                try:
                    product['price'] = float(price_match.group(1).replace(',', ''))
                except ValueError:
                    pass

        # Extract image
        img_element = card.find('img')
        if img_element:
            product['image'] = img_element.get('src', img_element.get('data-src', ''))

        # Check for Walmart+ or free shipping badges
        badges = card.find_all(['span', 'div'], class_=re.compile(r'badge|shipping|plus', re.I))
        for badge in badges:
            badge_text = badge.get_text(strip=True).lower()
            if 'walmart+' in badge_text or 'walmartplus' in badge_text:
                product['walmart_plus'] = True
            if 'free' in badge_text and 'shipping' in badge_text:
                product['free_shipping'] = True

        # Extract delivery info
        delivery_element = card.find(['span', 'div'], class_=re.compile(r'delivery|shipping', re.I))
        if delivery_element:
            delivery_text = delivery_element.get_text(strip=True).lower()
            product['delivery_days'] = self._extract_delivery_days(delivery_text)

        return product if product['title'] and product['price'] else None

    def _extract_delivery_days(self, delivery_text):
        """Extract estimated delivery days from delivery text"""
        if 'tomorrow' in delivery_text or 'today' in delivery_text:
            return 1

        # Look for X-day or X days pattern
        day_match = re.search(r'(\d+)[-\s]day', delivery_text)
        if day_match:
            return int(day_match.group(1))

        return None

    def _filter_products(self, products):
        """Filter products based on Walmart+ and delivery time"""
        filtered = []

        for product in products:
            # With Walmart+, most items have free shipping
            # Assume free shipping for Walmart+ or explicitly marked free shipping
            if product.get('walmart_plus') or product.get('free_shipping'):
                product['free_shipping'] = True

                # Prioritize items with 3 days or less delivery
                if product.get('delivery_days') is not None:
                    if product['delivery_days'] <= 3:
                        product['fast_delivery'] = True
                        filtered.insert(0, product)  # Prioritize fast delivery
                    else:
                        product['fast_delivery'] = False
                        filtered.append(product)
                else:
                    # Unknown delivery time, assume Walmart+ provides fast delivery
                    product['fast_delivery'] = True
                    filtered.append(product)
            else:
                # Include items even without Walmart+ but mark them
                product['fast_delivery'] = False
                filtered.append(product)

        return filtered
