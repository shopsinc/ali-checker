import requests
from bs4 import BeautifulSoup
import re
import logging
from urllib.parse import quote_plus

logger = logging.getLogger(__name__)

class AmazonScraper:
    def __init__(self):
        self.base_url = "https://www.amazon.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }

    def search_product(self, product_title, keywords=None):
        """
        Search for product on Amazon
        Returns list of matching products with Prime shipping
        """
        try:
            # Create search query
            search_query = self._create_search_query(product_title, keywords)
            search_url = f"{self.base_url}/s?k={quote_plus(search_query)}"

            logger.info(f"Amazon search URL: {search_url}")

            response = requests.get(search_url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # Extract product listings
            products = self._extract_products(soup)

            # Filter for Prime and fast delivery
            filtered_products = self._filter_products(products)

            return {
                'found': len(filtered_products) > 0,
                'count': len(filtered_products),
                'products': filtered_products[:5],  # Return top 5 matches
                'search_query': search_query
            }

        except Exception as e:
            logger.error(f"Error searching Amazon: {str(e)}")
            return {
                'found': False,
                'count': 0,
                'products': [],
                'error': str(e)
            }

    def _create_search_query(self, title, keywords):
        """Create optimized search query from title and keywords"""
        # Use first few keywords for more focused search
        if keywords and len(keywords) > 0:
            return ' '.join(keywords[:5])
        return title[:100]  # Limit title length

    def _extract_products(self, soup):
        """Extract product information from search results"""
        products = []

        # Find all product cards
        product_cards = soup.find_all('div', {'data-component-type': 's-search-result'})

        for card in product_cards[:10]:  # Limit to first 10 results
            try:
                product = self._parse_product_card(card)
                if product:
                    products.append(product)
            except Exception as e:
                logger.debug(f"Error parsing product card: {str(e)}")
                continue

        return products

    def _parse_product_card(self, card):
        """Parse individual product card"""
        product = {
            'title': '',
            'price': None,
            'original_price': None,
            'currency': 'USD',
            'url': '',
            'image': '',
            'prime': False,
            'delivery_days': None,
            'free_shipping': False,
            'rating': None,
            'review_count': 0
        }

        # Extract title
        title_element = card.find('h2')
        if title_element:
            title_link = title_element.find('a')
            if title_link:
                product['title'] = title_link.get_text(strip=True)
                product['url'] = self.base_url + title_link.get('href', '')

        # Extract price
        price_whole = card.find('span', class_='a-price-whole')
        price_fraction = card.find('span', class_='a-price-fraction')

        if price_whole:
            try:
                whole = price_whole.get_text(strip=True).replace(',', '').replace('.', '')
                fraction = price_fraction.get_text(strip=True) if price_fraction else '00'
                product['price'] = float(f"{whole}.{fraction}")
            except ValueError:
                pass

        # Check for Prime
        prime_element = card.find('i', class_='a-icon-prime')
        product['prime'] = prime_element is not None

        # Extract delivery information
        delivery_element = card.find('span', class_=re.compile(r'.*delivery.*', re.I))
        if delivery_element:
            delivery_text = delivery_element.get_text(strip=True).lower()
            product['delivery_days'] = self._extract_delivery_days(delivery_text)
            product['free_shipping'] = 'free' in delivery_text

        # Extract image
        img_element = card.find('img', class_='s-image')
        if img_element:
            product['image'] = img_element.get('src', '')

        # Extract rating
        rating_element = card.find('span', class_='a-icon-alt')
        if rating_element:
            rating_text = rating_element.get_text(strip=True)
            rating_match = re.search(r'([\d.]+)', rating_text)
            if rating_match:
                try:
                    product['rating'] = float(rating_match.group(1))
                except ValueError:
                    pass

        # Extract review count
        review_element = card.find('span', class_=re.compile(r'.*reviews.*', re.I))
        if review_element:
            review_text = review_element.get_text(strip=True)
            review_match = re.search(r'([\d,]+)', review_text)
            if review_match:
                try:
                    product['review_count'] = int(review_match.group(1).replace(',', ''))
                except ValueError:
                    pass

        return product if product['title'] and product['price'] else None

    def _extract_delivery_days(self, delivery_text):
        """Extract estimated delivery days from delivery text"""
        # Look for patterns like "Get it by Tomorrow", "2-day", "3 days", etc.
        if 'tomorrow' in delivery_text or 'today' in delivery_text:
            return 1

        # Look for X-day or X days pattern
        day_match = re.search(r'(\d+)[-\s]day', delivery_text)
        if day_match:
            return int(day_match.group(1))

        # Default to None if we can't determine
        return None

    def _filter_products(self, products):
        """Filter products based on Prime, free shipping, and delivery time"""
        filtered = []

        for product in products:
            # Must have Prime for free shipping
            if not product['prime']:
                continue

            # With Prime, shipping is free
            product['free_shipping'] = True

            # Prefer items with 3 days or less delivery
            # If delivery_days is None, we still include it but prioritize known fast delivery
            if product['delivery_days'] is not None:
                if product['delivery_days'] <= 3:
                    product['fast_delivery'] = True
                    filtered.insert(0, product)  # Prioritize fast delivery
                else:
                    product['fast_delivery'] = False
                    filtered.append(product)
            else:
                # Unknown delivery time, add to end
                product['fast_delivery'] = False
                filtered.append(product)

        return filtered
