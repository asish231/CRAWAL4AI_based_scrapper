"""
Advanced Web Scraper using crawl4ai
Handles infinite scroll, proxies, custom JS execution, and advanced extraction
"""

import os
import json
import csv
import logging
import argparse
import sys
from datetime import datetime
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse, urljoin
import re

from crawl4ai import AsyncWebCrawler
from bs4 import BeautifulSoup, NavigableString
import requests


class WebScraperConfig:
    """Configuration class for the web scraper"""
    
    def __init__(self):
        self.output_dir = "scraped_data"
        self.log_level = logging.INFO
        self.max_retries = 3
        self.delay_between_requests = 1
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        self.enable_infinite_scroll = True
        self.scroll_delay = 2
        self.max_scroll_attempts = 5


class AdvancedWebScraper:
    """Advanced web scraper with crawl4ai backend"""
    
    def __init__(self, config: Optional[WebScraperConfig] = None):
        self.config = config or WebScraperConfig()
        self.crawler = None
        self.setup_logging()
        self.setup_directories()
        self.scraped_data = []
        
    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = os.path.join(self.config.output_dir, "logs")
        os.makedirs(log_dir, exist_ok=True)
        
        log_file = os.path.join(log_dir, f"scraper_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        
        logging.basicConfig(
            level=self.config.log_level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def setup_directories(self):
        """Create necessary directories"""
        directories = [
            self.config.output_dir,
            os.path.join(self.config.output_dir, "json"),
            os.path.join(self.config.output_dir, "csv"),
            os.path.join(self.config.output_dir, "markdown"),
            os.path.join(self.config.output_dir, "html"),
            os.path.join(self.config.output_dir, "logs")
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            
    async def initialize_crawler(self, **kwargs):
        """Initialize the crawl4ai WebCrawler"""
        try:
            crawler_config = {
                'headless': kwargs.get('headless', True),
                'verbose': kwargs.get('verbose', True),
                'user_agent': kwargs.get('user_agent', self.config.user_agent)
            }
            
            self.crawler = AsyncWebCrawler(**crawler_config)
            self.logger.info("AsyncWebCrawler initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize crawler: {str(e)}")
            raise
            
    def validate_url(self, url: str) -> bool:
        """Validate URL format"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
            
    def clean_filename(self, url: str) -> str:
        """Generate clean filename from URL"""
        parsed = urlparse(url)
        domain = parsed.netloc.replace('www.', '')
        path = parsed.path.strip('/').replace('/', '_')
        
        if path:
            filename = f"{domain}_{path}"
        else:
            filename = domain
            
        # Remove invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        return filename[:100]  # Limit length
    
    def extract_structured_data(self, html: str, url: str) -> Dict[str, Any]:
        """Extract structured data from HTML using BeautifulSoup"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            base_url = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
            
            # Extract basic page information
            structured_data = {
                'page_info': self._extract_page_info(soup),
                'headings': self._extract_headings(soup),
                'paragraphs': self._extract_paragraphs(soup),
                'links': self._extract_links(soup, base_url),
                'images': self._extract_images(soup, base_url),
                'lists': self._extract_lists(soup),
                'tables': self._extract_tables(soup),
                'forms': self._extract_forms(soup),
                'meta_data': self._extract_meta_data(soup),
                'social_media': self._extract_social_media(soup),
                'contact_info': self._extract_contact_info(soup),
                'navigation': self._extract_navigation(soup),
                'content_sections': self._extract_content_sections(soup)
            }
            
            return structured_data
            
        except Exception as e:
            self.logger.error(f"Error extracting structured data: {str(e)}")
            return {}
    
    def _extract_page_info(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract basic page information"""
        title = soup.find('title')
        description = soup.find('meta', attrs={'name': 'description'})
        keywords = soup.find('meta', attrs={'name': 'keywords'})
        author = soup.find('meta', attrs={'name': 'author'})
        
        return {
            'title': title.get_text().strip() if title else '',
            'description': description.get('content', '') if description else '',
            'keywords': keywords.get('content', '') if keywords else '',
            'author': author.get('content', '') if author else '',
            'language': soup.get('lang', ''),
            'charset': self._get_charset(soup)
        }
    
    def _get_charset(self, soup: BeautifulSoup) -> str:
        """Extract charset from meta tags"""
        charset_meta = soup.find('meta', attrs={'charset': True})
        if charset_meta:
            return charset_meta.get('charset', '')
        
        content_type = soup.find('meta', attrs={'http-equiv': 'Content-Type'})
        if content_type:
            content = content_type.get('content', '')
            if 'charset=' in content:
                return content.split('charset=')[1].strip()
        return ''
    
    def _extract_headings(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract all headings with hierarchy"""
        headings = []
        for i in range(1, 7):  # h1 to h6
            for heading in soup.find_all(f'h{i}'):
                headings.append({
                    'level': i,
                    'text': heading.get_text().strip(),
                    'id': heading.get('id', ''),
                    'class': ' '.join(heading.get('class', []))
                })
        return headings
    
    def _extract_paragraphs(self, soup: BeautifulSoup) -> List[str]:
        """Extract all paragraph text"""
        paragraphs = []
        for p in soup.find_all('p'):
            text = p.get_text().strip()
            if text and len(text) > 10:  # Filter out very short paragraphs
                paragraphs.append(text)
        return paragraphs
    
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> Dict[str, List[Dict[str, str]]]:
        """Extract and categorize links"""
        internal_links = []
        external_links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href'].strip()
            text = link.get_text().strip()
            title = link.get('title', '')
            
            if not href or href.startswith('#'):
                continue
                
            # Convert relative URLs to absolute
            if href.startswith('/'):
                full_url = base_url + href
            elif href.startswith('http'):
                full_url = href
            else:
                full_url = urljoin(base_url, href)
            
            link_data = {
                'url': full_url,
                'text': text,
                'title': title,
                'original_href': href
            }
            
            # Categorize as internal or external
            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                internal_links.append(link_data)
            else:
                external_links.append(link_data)
        
        return {
            'internal': internal_links,
            'external': external_links
        }
    
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Extract image information"""
        images = []
        for img in soup.find_all('img'):
            src = img.get('src', '')
            if src:
                # Convert relative URLs to absolute
                if src.startswith('/'):
                    full_url = base_url + src
                elif src.startswith('http'):
                    full_url = src
                else:
                    full_url = urljoin(base_url, src)
                
                images.append({
                    'src': full_url,
                    'alt': img.get('alt', ''),
                    'title': img.get('title', ''),
                    'width': img.get('width', ''),
                    'height': img.get('height', ''),
                    'class': ' '.join(img.get('class', []))
                })
        return images
    
    def _extract_lists(self, soup: BeautifulSoup) -> Dict[str, List[Dict[str, Any]]]:
        """Extract ordered and unordered lists"""
        lists = {'ordered': [], 'unordered': []}
        
        # Unordered lists
        for ul in soup.find_all('ul'):
            items = [li.get_text().strip() for li in ul.find_all('li')]
            if items:
                lists['unordered'].append({
                    'items': items,
                    'class': ' '.join(ul.get('class', []))
                })
        
        # Ordered lists
        for ol in soup.find_all('ol'):
            items = [li.get_text().strip() for li in ol.find_all('li')]
            if items:
                lists['ordered'].append({
                    'items': items,
                    'class': ' '.join(ol.get('class', []))
                })
        
        return lists
    
    def _extract_tables(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract table data"""
        tables = []
        for table in soup.find_all('table'):
            table_data = {
                'headers': [],
                'rows': [],
                'class': ' '.join(table.get('class', []))
            }
            
            # Extract headers
            thead = table.find('thead')
            if thead:
                header_row = thead.find('tr')
                if header_row:
                    table_data['headers'] = [th.get_text().strip() for th in header_row.find_all(['th', 'td'])]
            
            # Extract rows
            tbody = table.find('tbody') or table
            for row in tbody.find_all('tr'):
                cells = [td.get_text().strip() for td in row.find_all(['td', 'th'])]
                if cells:
                    table_data['rows'].append(cells)
            
            if table_data['headers'] or table_data['rows']:
                tables.append(table_data)
        
        return tables
    
    def _extract_forms(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract form information"""
        forms = []
        for form in soup.find_all('form'):
            form_data = {
                'action': form.get('action', ''),
                'method': form.get('method', 'get').lower(),
                'fields': []
            }
            
            # Extract form fields
            for field in form.find_all(['input', 'textarea', 'select']):
                field_data = {
                    'type': field.get('type', field.name),
                    'name': field.get('name', ''),
                    'id': field.get('id', ''),
                    'placeholder': field.get('placeholder', ''),
                    'required': field.has_attr('required')
                }
                
                if field.name == 'select':
                    options = [option.get_text().strip() for option in field.find_all('option')]
                    field_data['options'] = options
                
                form_data['fields'].append(field_data)
            
            forms.append(form_data)
        
        return forms
    
    def _extract_meta_data(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract meta tags"""
        meta_data = {}
        for meta in soup.find_all('meta'):
            name = meta.get('name') or meta.get('property') or meta.get('http-equiv')
            content = meta.get('content')
            if name and content:
                meta_data[name] = content
        return meta_data
    
    def _extract_social_media(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract social media links"""
        social_platforms = {
            'facebook': ['facebook.com', 'fb.com'],
            'twitter': ['twitter.com', 'x.com'],
            'instagram': ['instagram.com'],
            'linkedin': ['linkedin.com'],
            'youtube': ['youtube.com', 'youtu.be'],
            'github': ['github.com'],
            'discord': ['discord.gg', 'discord.com']
        }
        
        social_links = {platform: [] for platform in social_platforms}
        
        for link in soup.find_all('a', href=True):
            href = link['href'].lower()
            for platform, domains in social_platforms.items():
                if any(domain in href for domain in domains):
                    social_links[platform].append(link['href'])
                    break
        
        # Remove empty lists
        return {k: v for k, v in social_links.items() if v}
    
    def _extract_contact_info(self, soup: BeautifulSoup) -> Dict[str, List[str]]:
        """Extract contact information"""
        contact_info = {
            'emails': [],
            'phones': [],
            'addresses': []
        }
        
        text_content = soup.get_text()
        
        # Extract emails
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        contact_info['emails'] = list(set(re.findall(email_pattern, text_content)))
        
        # Extract phone numbers (basic patterns)
        phone_patterns = [
            r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # US format
            r'\b\(\d{3}\)\s?\d{3}[-.]?\d{4}\b',  # (123) 456-7890
            r'\b\+\d{1,3}[-.\s]?\d{1,14}\b'  # International
        ]
        
        for pattern in phone_patterns:
            contact_info['phones'].extend(re.findall(pattern, text_content))
        
        contact_info['phones'] = list(set(contact_info['phones']))
        
        return {k: v for k, v in contact_info.items() if v}
    
    def _extract_navigation(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract navigation menus"""
        navigation = []
        
        # Look for common navigation elements
        nav_selectors = ['nav', '.navigation', '.menu', '.navbar', '#menu', '#navigation']
        
        for selector in nav_selectors:
            nav_elements = soup.select(selector)
            for nav in nav_elements:
                nav_links = []
                for link in nav.find_all('a', href=True):
                    nav_links.append({
                        'text': link.get_text().strip(),
                        'href': link['href'],
                        'title': link.get('title', '')
                    })
                
                if nav_links:
                    navigation.append({
                        'selector': selector,
                        'links': nav_links
                    })
        
        return navigation
    
    def _extract_content_sections(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract main content sections"""
        sections = []
        
        # Look for semantic HTML5 elements and common content containers
        content_selectors = ['main', 'article', 'section', '.content', '.main-content', '#content']
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text().strip()
                if text and len(text) > 50:  # Filter out very short sections
                    sections.append({
                        'selector': selector,
                        'text': text[:500] + '...' if len(text) > 500 else text,  # Truncate long text
                        'full_length': len(text)
                    })
        
        return sections
    
    def _organize_scraped_data(self, url: str, result: Any, structured_data: Dict[str, Any], html_content: str, start_time: datetime) -> Dict[str, Any]:
        """Organize scraped data in the requested format: title, photos, reviews, tags + scraping time"""
        
        # Basic page information
        page_info = structured_data.get('page_info', {})
        
        # Extract photos (all images)
        photos = self._extract_photos(structured_data)
        
        # Extract reviews/comments (from content analysis)
        reviews = self._extract_reviews(structured_data, page_info)
        
        # Extract tags (keywords and content-based tags)
        tags = self._extract_tags(structured_data, page_info)
        
        # Calculate scraping time
        end_time = datetime.now()
        scraping_time_seconds = (end_time - start_time).total_seconds()
        
        # Create the final organized structure in the requested format
        organized_data = {
            "title": page_info.get('title', 'Untitled Page'),
            "photos": photos,
            "reviews": reviews,
            "tags": tags,
            "scraping_info": {
                "url": url,
                "scraped_at": end_time.isoformat(),
                "scraping_time_seconds": round(scraping_time_seconds, 2),
                "success": result.success if hasattr(result, 'success') else True,
                "status_code": result.status_code if hasattr(result, 'status_code') else None
            }
        }
        
        return organized_data
    
    def _extract_photos(self, structured_data: Dict[str, Any]) -> List[str]:
        """Extract all image URLs as photos array"""
        images = structured_data.get('images', [])
        photos = []
        
        for img in images:
            src = img.get('src', '')
            if src and src.startswith('http'):  # Only include valid URLs
                photos.append(src)
        
        return photos
    
    def _extract_reviews(self, structured_data: Dict[str, Any], page_info: Dict[str, str]) -> List[Dict[str, Any]]:
        """Extract ALL content as comprehensive reviews/data points"""
        reviews = []
        paragraphs = structured_data.get('paragraphs', [])
        headings = structured_data.get('headings', [])
        lists = structured_data.get('lists', {})
        tables = structured_data.get('tables', [])
        links = structured_data.get('links', {})
        
        # Extract ALL paragraphs as individual content pieces
        for i, paragraph in enumerate(paragraphs):
            if len(paragraph.strip()) > 20:  # Include all meaningful content
                reviews.append({
                    "user": f"Content Block {i+1}",
                    "text": paragraph,
                    "rating": self._estimate_rating_from_text(paragraph),
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "source": "paragraph_content",
                    "content_type": "text",
                    "word_count": len(paragraph.split())
                })
        
        # Extract ALL headings as content pieces
        for i, heading in enumerate(headings):
            if heading.get('text', '').strip():
                reviews.append({
                    "user": f"Heading Level {heading.get('level', 1)}",
                    "text": heading.get('text', ''),
                    "rating": 5,  # Headings are important content
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "source": "heading_content",
                    "content_type": "heading",
                    "heading_level": heading.get('level', 1),
                    "heading_id": heading.get('id', ''),
                    "word_count": len(heading.get('text', '').split())
                })
        
        # Extract ALL list items as content pieces
        for list_type, list_data in lists.items():
            for list_idx, list_item in enumerate(list_data):
                for item_idx, item in enumerate(list_item.get('items', [])):
                    if item.strip():
                        reviews.append({
                            "user": f"{list_type.title()} List Item",
                            "text": item,
                            "rating": 4,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "source": f"{list_type}_list",
                            "content_type": "list_item",
                            "list_index": list_idx,
                            "item_index": item_idx,
                            "word_count": len(item.split())
                        })
        
        # Extract ALL table data as content pieces
        for table_idx, table in enumerate(tables):
            # Table headers
            for header_idx, header in enumerate(table.get('headers', [])):
                if header.strip():
                    reviews.append({
                        "user": f"Table {table_idx+1} Header",
                        "text": header,
                        "rating": 5,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                        "source": "table_header",
                        "content_type": "table_header",
                        "table_index": table_idx,
                        "header_index": header_idx,
                        "word_count": len(header.split())
                    })
            
            # Table rows
            for row_idx, row in enumerate(table.get('rows', [])):
                for cell_idx, cell in enumerate(row):
                    if cell.strip():
                        reviews.append({
                            "user": f"Table {table_idx+1} Cell",
                            "text": cell,
                            "rating": 3,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "source": "table_cell",
                            "content_type": "table_cell",
                            "table_index": table_idx,
                            "row_index": row_idx,
                            "cell_index": cell_idx,
                            "word_count": len(cell.split())
                        })
        
        # Extract ALL link text as content pieces
        all_links = links.get('internal', []) + links.get('external', [])
        for link_idx, link in enumerate(all_links[:50]):  # Limit to first 50 links
            link_text = link.get('text', '').strip()
            if link_text and len(link_text) > 3:
                reviews.append({
                    "user": f"Link Text {link_idx+1}",
                    "text": link_text,
                    "rating": 3,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "source": "link_text",
                    "content_type": "link",
                    "link_url": link.get('url', ''),
                    "link_title": link.get('title', ''),
                    "word_count": len(link_text.split())
                })
        
        return reviews
    
    def _extract_author_from_context(self, text: str, structured_data: Dict[str, Any]) -> str:
        """Try to extract author name from context"""
        # Look for common author patterns
        author_patterns = [
            r'by\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'author:\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
            r'written by\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        ]
        
        for pattern in author_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        # Check page metadata for author
        page_info = structured_data.get('page_info', {})
        if page_info.get('author'):
            return page_info['author']
        
        # Default anonymous user
        return "Anonymous User"
    
    def _estimate_rating_from_text(self, text: str) -> int:
        """Estimate rating based on sentiment keywords"""
        positive_words = ['excellent', 'amazing', 'great', 'wonderful', 'fantastic', 'love', 'perfect', 'outstanding']
        negative_words = ['terrible', 'awful', 'bad', 'horrible', 'hate', 'worst', 'disappointing']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            return 5 if positive_count >= 2 else 4
        elif negative_count > positive_count:
            return 1 if negative_count >= 2 else 2
        else:
            return 3  # Neutral
    
    def _extract_tags(self, structured_data: Dict[str, Any], page_info: Dict[str, str]) -> List[str]:
        """Extract tags from page content and metadata"""
        tags = []
        
        # Get keywords from meta tags
        keywords = page_info.get('keywords', '')
        if keywords:
            meta_tags = [k.strip() for k in keywords.split(',') if k.strip()]
            tags.extend(meta_tags)
        
        # Analyze content for tags
        headings = structured_data.get('headings', [])
        paragraphs = structured_data.get('paragraphs', [])
        
        # Extract from headings
        heading_text = ' '.join([h.get('text', '') for h in headings]).lower()
        
        # Common category tags based on content analysis
        content_categories = {
            'technology': ['tech', 'software', 'programming', 'code', 'development', 'api', 'web', 'app'],
            'business': ['business', 'company', 'startup', 'entrepreneur', 'market', 'finance'],
            'education': ['education', 'learning', 'tutorial', 'guide', 'course', 'teach'],
            'news': ['news', 'article', 'report', 'update', 'announcement'],
            'entertainment': ['entertainment', 'movie', 'music', 'game', 'fun', 'show'],
            'travel': ['travel', 'trip', 'destination', 'hotel', 'restaurant', 'tourism'],
            'health': ['health', 'medical', 'fitness', 'wellness', 'doctor'],
            'science': ['science', 'research', 'study', 'experiment', 'discovery'],
            'sports': ['sport', 'game', 'team', 'player', 'match', 'competition'],
            'food': ['food', 'recipe', 'cooking', 'restaurant', 'cuisine', 'dish']
        }
        
        # Check content against categories
        all_text = (heading_text + ' ' + ' '.join(paragraphs[:3])).lower()
        
        for category, keywords_list in content_categories.items():
            if any(keyword in all_text for keyword in keywords_list):
                tags.append(category.title())
        
        # Extract domain-based tags
        social_media = structured_data.get('social_media', {})
        if social_media.get('github'):
            tags.append('Open Source')
        if social_media.get('twitter') or social_media.get('linkedin'):
            tags.append('Social Media')
        
        # Page type tags
        if structured_data.get('forms'):
            tags.append('Interactive')
        if structured_data.get('tables'):
            tags.append('Data')
        if len(structured_data.get('images', [])) > 5:
            tags.append('Visual Content')
        
        # Remove duplicates and limit
        tags = list(set(tags))[:10]  # Limit to 10 tags
        
        # If no tags found, add generic ones
        if not tags:
            tags = ['Web Content', 'Information']
        
        return tags
    
    def _organize_content_hierarchy(self, structured_data: Dict[str, Any]) -> Dict[str, Any]:
        """Organize content with proper hierarchy"""
        headings = structured_data.get('headings', [])
        paragraphs = structured_data.get('paragraphs', [])
        lists = structured_data.get('lists', {})
        tables = structured_data.get('tables', [])
        sections = structured_data.get('content_sections', [])
        
        # Create content sections with hierarchical structure
        content_sections = []
        current_section = None
        
        for heading in headings:
            if heading['level'] == 1:  # Main section
                if current_section:
                    content_sections.append(current_section)
                current_section = {
                    "title": heading['text'],
                    "level": heading['level'],
                    "id": heading.get('id', ''),
                    "subsections": [],
                    "content": []
                }
            elif heading['level'] == 2 and current_section:  # Subsection
                current_section['subsections'].append({
                    "title": heading['text'],
                    "level": heading['level'],
                    "id": heading.get('id', ''),
                    "content": []
                })
        
        if current_section:
            content_sections.append(current_section)
        
        return {
            "sections": content_sections,
            "paragraphs": paragraphs[:10],  # Limit to first 10 paragraphs
            "lists": {
                "bullet_points": [item['items'] for item in lists.get('unordered', [])],
                "numbered_lists": [item['items'] for item in lists.get('ordered', [])]
            },
            "tables": [
                {
                    "headers": table.get('headers', []),
                    "rows": table.get('rows', [])[:5],  # Limit to first 5 rows
                    "total_rows": len(table.get('rows', []))
                }
                for table in tables
            ],
            "main_content": sections[0]['text'] if sections else ""
        }
    
    def _organize_media(self, structured_data: Dict[str, Any]) -> Dict[str, Any]:
        """Organize media assets"""
        images = structured_data.get('images', [])
        
        # Categorize images
        photos = []
        icons = []
        logos = []
        other_images = []
        
        for img in images:
            alt_text = img.get('alt', '').lower()
            src = img.get('src', '').lower()
            
            if any(keyword in alt_text or keyword in src for keyword in ['logo', 'brand']):
                logos.append(img['src'])
            elif any(keyword in alt_text or keyword in src for keyword in ['icon', 'button']):
                icons.append(img['src'])
            elif any(keyword in alt_text for keyword in ['photo', 'image', 'picture']):
                photos.append(img['src'])
            else:
                other_images.append({
                    "url": img['src'],
                    "alt": img.get('alt', ''),
                    "title": img.get('title', '')
                })
        
        return {
            "photos": photos,
            "icons": icons,
            "logos": logos,
            "images": other_images,
            "total_media_count": len(images)
        }
    
    def _organize_links(self, structured_data: Dict[str, Any]) -> Dict[str, Any]:
        """Organize navigation and links"""
        links_data = structured_data.get('links', {})
        navigation_data = structured_data.get('navigation', [])
        social_media = structured_data.get('social_media', {})
        
        # Main navigation
        main_nav = []
        if navigation_data:
            main_nav = navigation_data[0].get('links', []) if navigation_data else []
        
        # External resources
        external_links = links_data.get('external', [])
        resource_links = [
            {
                "title": link.get('text', ''),
                "url": link.get('url', ''),
                "domain": urlparse(link.get('url', '')).netloc
            }
            for link in external_links[:10]  # Limit to first 10
        ]
        
        return {
            "main_menu": [
                {
                    "title": link.get('text', ''),
                    "url": link.get('href', '')
                }
                for link in main_nav[:10]  # Limit to first 10
            ],
            "internal_links": len(links_data.get('internal', [])),
            "external_resources": resource_links,
            "social_media": social_media
        }
    
    def _organize_interactive_elements(self, structured_data: Dict[str, Any]) -> Dict[str, Any]:
        """Organize interactive elements"""
        forms = structured_data.get('forms', [])
        
        # Process forms
        form_elements = []
        for form in forms:
            form_fields = []
            for field in form.get('fields', []):
                form_fields.append({
                    "type": field.get('type', ''),
                    "name": field.get('name', ''),
                    "required": field.get('required', False),
                    "placeholder": field.get('placeholder', '')
                })
            
            form_elements.append({
                "action": form.get('action', ''),
                "method": form.get('method', 'get'),
                "fields": form_fields
            })
        
        return {
            "forms": form_elements,
            "has_search": any('search' in str(form).lower() for form in forms),
            "has_contact_form": any('contact' in str(form).lower() or 'email' in str(form).lower() for form in forms)
        }
    
    def _extract_page_features(self, structured_data: Dict[str, Any], page_info: Dict[str, str]) -> Dict[str, Any]:
        """Extract page features and create tags"""
        
        # Extract keywords and tags
        keywords = page_info.get('keywords', '').split(',') if page_info.get('keywords') else []
        keywords = [k.strip() for k in keywords if k.strip()]
        
        # Analyze content for additional tags
        content_tags = []
        headings = structured_data.get('headings', [])
        paragraphs = structured_data.get('paragraphs', [])
        
        # Extract common themes from headings
        heading_text = ' '.join([h.get('text', '') for h in headings]).lower()
        paragraph_text = ' '.join(paragraphs[:3]).lower()  # First 3 paragraphs
        
        # Common web page categories
        if any(word in heading_text for word in ['documentation', 'docs', 'guide', 'tutorial']):
            content_tags.append('documentation')
        if any(word in heading_text for word in ['blog', 'article', 'post', 'news']):
            content_tags.append('blog')
        if any(word in heading_text for word in ['product', 'service', 'pricing', 'buy']):
            content_tags.append('commercial')
        if any(word in heading_text for word in ['about', 'team', 'company', 'contact']):
            content_tags.append('corporate')
        
        # Technical features
        has_forms = len(structured_data.get('forms', [])) > 0
        has_tables = len(structured_data.get('tables', [])) > 0
        has_navigation = len(structured_data.get('navigation', [])) > 0
        has_social_media = len(structured_data.get('social_media', {})) > 0
        
        return {
            "keywords": keywords,
            "tags": content_tags,
            "page_type": self._determine_page_type(structured_data, page_info),
            "language": page_info.get('language', 'en'),
            "has_forms": has_forms,
            "has_tables": has_tables,
            "has_navigation": has_navigation,
            "has_social_media": has_social_media,
            "content_length": len(' '.join(paragraphs)),
            "heading_count": len(headings),
            "link_count": len(structured_data.get('links', {}).get('internal', [])) + len(structured_data.get('links', {}).get('external', []))
        }
    
    def _determine_page_type(self, structured_data: Dict[str, Any], page_info: Dict[str, str]) -> str:
        """Determine the type of page based on content analysis"""
        title = page_info.get('title', '').lower()
        headings = [h.get('text', '').lower() for h in structured_data.get('headings', [])]
        
        # Check for common page types
        if any('home' in text or 'welcome' in text for text in [title] + headings):
            return 'homepage'
        elif any('about' in text for text in [title] + headings):
            return 'about'
        elif any('contact' in text for text in [title] + headings):
            return 'contact'
        elif any('blog' in text or 'article' in text for text in [title] + headings):
            return 'blog'
        elif any('product' in text or 'service' in text for text in [title] + headings):
            return 'product'
        elif any('doc' in text or 'guide' in text or 'tutorial' in text for text in [title] + headings):
            return 'documentation'
        else:
            return 'general'
    
    def _organize_metadata(self, structured_data: Dict[str, Any], result: Any) -> Dict[str, Any]:
        """Organize technical metadata"""
        meta_data = structured_data.get('meta_data', {})
        contact_info = structured_data.get('contact_info', {})
        
        return {
            "seo": {
                "meta_description": meta_data.get('description', ''),
                "meta_keywords": meta_data.get('keywords', ''),
                "viewport": meta_data.get('viewport', ''),
                "generator": meta_data.get('generator', '')
            },
            "contact": contact_info,
            "technical": {
                "charset": structured_data.get('page_info', {}).get('charset', ''),
                "language": structured_data.get('page_info', {}).get('language', ''),
                "crawl_success": result.success if hasattr(result, 'success') else True,
                "response_code": result.status_code if hasattr(result, 'status_code') else None
            }
        }
        
    async def scrape_url(self, url: str, **kwargs) -> Dict[str, Any]:
        """Scrape a single URL (async) using context manager"""
        if not self.validate_url(url):
            raise ValueError(f"Invalid URL: {url}")
        
        # Record start time for scraping duration
        start_time = datetime.now()
        self.logger.info(f"Scraping URL: {url}")
        
        # Prepare crawler config
        crawler_config = {
            'headless': kwargs.get('headless', True),
            'verbose': kwargs.get('verbose', False),
            'user_agent': kwargs.get('user_agent', self.config.user_agent)
        }
        
        try:
            async with AsyncWebCrawler(**crawler_config) as crawler:
                # Prepare scrape config
                scrape_config = {'url': url}
                
                # Add optional parameters
                if kwargs.get('js_code'):
                    scrape_config['js_code'] = kwargs['js_code']
                if kwargs.get('wait_for'):
                    scrape_config['wait_for'] = kwargs['wait_for']
                if kwargs.get('css_selector'):
                    scrape_config['css_selector'] = kwargs['css_selector']
                if kwargs.get('extraction_strategy'):
                    scrape_config['extraction_strategy'] = kwargs['extraction_strategy']
                if kwargs.get('bypass_cache', False):
                    scrape_config['bypass_cache'] = True
                
                # Handle infinite scroll
                if self.config.enable_infinite_scroll and kwargs.get('infinite_scroll', True):
                    scroll_js = f"""
                    let scrollCount = 0;
                    const maxScrolls = {self.config.max_scroll_attempts};
                    const scrollDelay = {self.config.scroll_delay * 1000};
                    
                    async function scrollToBottom() {{
                        return new Promise((resolve) => {{
                            const totalHeight = document.body.scrollHeight;
                            window.scrollTo(0, totalHeight);
                            setTimeout(() => {{
                                scrollCount++;
                                if (scrollCount < maxScrolls && document.body.scrollHeight > totalHeight) {{
                                    scrollToBottom().then(resolve);
                                }} else {{
                                    resolve();
                                }}
                            }}, scrollDelay);
                        }});
                    }}
                    
                    await scrollToBottom();
                    """
                    scrape_config['js_code'] = scroll_js
                
                # Run the crawler
                result = await crawler.arun(**scrape_config)
                
                # Extract structured data using BeautifulSoup
                html_content = result.html if hasattr(result, 'html') else ''
                structured_data = self.extract_structured_data(html_content, url) if html_content else {}
                
                # Process the result with the new format including start_time
                scraped_data = self._organize_scraped_data(url, result, structured_data, html_content, start_time)
                
                self.scraped_data.append(scraped_data)
                self.logger.info(f"Successfully scraped: {url}")
                return scraped_data
                
        except Exception as e:
            error_msg = f"Error scraping {url}: {str(e)}"
            self.logger.error(error_msg)
            error_data = {
                'title': 'Error Page',
                'photos': [],
                'reviews': [],
                'tags': ['Error', 'Failed'],
                'scraping_info': {
                    'url': url,
                    'scraped_at': datetime.now().isoformat(),
                    'scraping_time_seconds': (datetime.now() - start_time).total_seconds(),
                    'success': False,
                    'error': str(e)
                }
            }
            self.scraped_data.append(error_data)
            return error_data

    async def scrape_multiple_urls(self, urls: List[str], **kwargs) -> List[Dict[str, Any]]:
        """Scrape multiple URLs (async)"""
        results = []
        for i, url in enumerate(urls, 1):
            self.logger.info(f"Processing URL {i}/{len(urls)}: {url}")
            try:
                result = await self.scrape_url(url, **kwargs)
                results.append(result)
                if i < len(urls) and self.config.delay_between_requests > 0:
                    import asyncio
                    await asyncio.sleep(self.config.delay_between_requests)
            except Exception as e:
                self.logger.error(f"Failed to scrape {url}: {str(e)}")
                results.append({
                    'url': url,
                    'error': str(e),
                    'success': False,
                    'scraped_at': datetime.now().isoformat()
                })
        return results
        
    def save_data(self, data: List[Dict[str, Any]], filename_prefix: str = "scraped_data"):
        """Save scraped data in multiple formats"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Save as JSON
        json_file = os.path.join(self.config.output_dir, "json", f"{filename_prefix}_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        self.logger.info(f"Data saved to JSON: {json_file}")
        
        # Save as CSV
        if data:
            csv_file = os.path.join(self.config.output_dir, "csv", f"{filename_prefix}_{timestamp}.csv")
            
            # Flatten data for CSV
            csv_data = []
            for item in data:
                flat_item = {
                    'url': item.get('url', ''),
                    'title': item.get('title', ''),
                    'success': item.get('success', False),
                    'status_code': item.get('status_code', ''),
                    'scraped_at': item.get('scraped_at', ''),
                    'error_message': item.get('error_message', ''),
                    'content_length': len(item.get('markdown', '')),
                    'links_count': len(item.get('links', {})),
                    'media_count': len(item.get('media', {}))
                }
                csv_data.append(flat_item)
                
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                if csv_data:
                    writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                    writer.writeheader()
                    writer.writerows(csv_data)
            self.logger.info(f"Data saved to CSV: {csv_file}")
            
        # Save individual markdown files
        for item in data:
            if item.get('markdown') and item.get('success'):
                filename = self.clean_filename(item['url'])
                md_file = os.path.join(self.config.output_dir, "markdown", f"{filename}_{timestamp}.md")
                
                with open(md_file, 'w', encoding='utf-8') as f:
                    f.write(f"# {item.get('title', 'Untitled')}\n\n")
                    f.write(f"**URL:** {item['url']}\n")
                    f.write(f"**Scraped at:** {item['scraped_at']}\n\n")
                    f.write("---\n\n")
                    f.write(item['markdown'])
                    
        # Save individual HTML files
        for item in data:
            if item.get('html') and item.get('success'):
                filename = self.clean_filename(item['url'])
                html_file = os.path.join(self.config.output_dir, "html", f"{filename}_{timestamp}.html")
                
                with open(html_file, 'w', encoding='utf-8') as f:
                    f.write(item['html'])
                    
    def get_statistics(self) -> Dict[str, Any]:
        """Get scraping statistics"""
        if not self.scraped_data:
            return {"message": "No data scraped yet"}
            
        successful = [item for item in self.scraped_data if item.get('scraping_info', {}).get('success', False)]
        failed = [item for item in self.scraped_data if not item.get('scraping_info', {}).get('success', False)]
        
        return {
            'total_urls': len(self.scraped_data),
            'successful': len(successful),
            'failed': len(failed),
            'success_rate': len(successful) / len(self.scraped_data) * 100 if self.scraped_data else 0,
            'total_photos': sum(len(item.get('photos', [])) for item in successful),
            'total_reviews': sum(len(item.get('reviews', [])) for item in successful),
            'total_tags': sum(len(item.get('tags', [])) for item in successful),
            'average_scraping_time': sum(item.get('scraping_info', {}).get('scraping_time_seconds', 0) for item in successful) / len(successful) if successful else 0
        }
        
    async def cleanup(self):
        """Cleanup resources"""
        if self.crawler:
            try:
                await self.crawler.close()
                self.crawler = None
                self.logger.info("Crawler cleaned up")
            except Exception as e:
                self.logger.error(f"Error during cleanup: {str(e)}")


def load_urls_from_file(file_path: str) -> List[str]:
    """Load URLs from a text file (one URL per line)"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        return urls
    except Exception as e:
        print(f"Error loading URLs from file: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(
        description="Advanced Web Scraper using crawl4ai",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape a single URL
  python main.py -u https://example.com
  
  # Scrape multiple URLs
  python main.py -u https://example.com https://httpbin.org/html
  
  # Scrape URLs from file
  python main.py -f urls.txt
  
  # Scrape with custom settings
  python main.py -u https://example.com --headless false --infinite-scroll false
        """
    )
    
    # URL input options
    url_group = parser.add_mutually_exclusive_group(required=True)
    url_group.add_argument('-u', '--urls', nargs='+', help='URLs to scrape')
    url_group.add_argument('-f', '--file', help='File containing URLs (one per line)')
    
    # Scraping options
    parser.add_argument('--headless', type=str, choices=['true', 'false'], default='true',
                       help='Run browser in headless mode (default: true)')
    parser.add_argument('--infinite-scroll', type=str, choices=['true', 'false'], default='true',
                       help='Enable infinite scroll handling (default: true)')
    parser.add_argument('--delay', type=float, default=1.0,
                       help='Delay between requests in seconds (default: 1.0)')
    parser.add_argument('--max-retries', type=int, default=3,
                       help='Maximum number of retries per URL (default: 3)')
    
    # Advanced options
    parser.add_argument('--js-code', help='Custom JavaScript code to execute')
    parser.add_argument('--css-selector', help='CSS selector for content extraction')
    parser.add_argument('--wait-for', help='CSS selector or time to wait for')
    parser.add_argument('--user-agent', help='Custom user agent string')
    
    # Output options
    parser.add_argument('--output-dir', default='scraped_data',
                       help='Output directory for scraped data (default: scraped_data)')
    parser.add_argument('--filename-prefix', default='scraped_data',
                       help='Prefix for output files (default: scraped_data)')
    
    # Other options
    parser.add_argument('--verbose', action='store_true',
                       help='Enable verbose logging')
    parser.add_argument('--stats-only', action='store_true',
                       help='Only show statistics, don\'t save files')
    
    args = parser.parse_args()
    # Get URLs
    if args.urls:
        urls = args.urls
    else:
        urls = load_urls_from_file(args.file)
        if not urls:
            print("No valid URLs found in file")
            sys.exit(1)
    print(f"Found {len(urls)} URLs to scrape")
    config = WebScraperConfig()
    config.output_dir = args.output_dir
    config.delay_between_requests = args.delay
    config.max_retries = args.max_retries
    config.enable_infinite_scroll = args.infinite_scroll.lower() == 'true'
    if args.user_agent:
        config.user_agent = args.user_agent
    scraper = AdvancedWebScraper(config)
    async def async_main():
        # Prepare scraping options
        scrape_options = {
            'headless': args.headless.lower() == 'true',
            'verbose': args.verbose,
            'infinite_scroll': args.infinite_scroll.lower() == 'true'
        }
        if args.js_code:
            scrape_options['js_code'] = args.js_code
        if args.css_selector:
            scrape_options['css_selector'] = args.css_selector
        if args.wait_for:
            scrape_options['wait_for'] = args.wait_for
        print("Starting scraping process...")
        results = await scraper.scrape_multiple_urls(urls, **scrape_options)
        if not args.stats_only:
            scraper.save_data(results, args.filename_prefix)
            print(f"Data saved to {config.output_dir}/")
        stats = scraper.get_statistics()
        print("\n" + "="*50)
        print("SCRAPING STATISTICS")
        print("="*50)
        for key, value in stats.items():
            if isinstance(value, float):
                print(f"{key.replace('_', ' ').title()}: {value:.2f}")
            else:
                print(f"{key.replace('_', ' ').title()}: {value}")
        failed_urls = [item['url'] for item in results if not item.get('success')]
        if failed_urls:
            print(f"\nFailed URLs ({len(failed_urls)}):")
            for url in failed_urls:
                print(f"  - {url}")
        print("\nScraping completed!")
    try:
        import asyncio
        asyncio.run(async_main())
    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error during scraping: {e}")
        sys.exit(1)
    finally:
        pass  # Cleanup is handled by context manager now


if __name__ == "__main__":
    # If no command line arguments, run a simple example
    if len(sys.argv) == 1:
        print("Advanced Web Scraper - Running example...")
        
        async def run_example():
            scraper = AdvancedWebScraper()
            try:
                result = await scraper.scrape_url("https://example.com")
                
                if result.get('success'):
                    scraper.save_data([result], "example")
                    print(f"Successfully scraped example.com")
                    print(f"Title: {result.get('title', 'N/A')}")
                    print(f"Content length: {len(result.get('markdown', ''))}")
                    print(f"Data saved to: scraped_data/")
                else:
                    print(f"Failed to scrape: {result.get('error', 'Unknown error')}")
            finally:
                pass  # Cleanup is handled by context manager now
        
        import asyncio
        asyncio.run(run_example())
    else:
        main()