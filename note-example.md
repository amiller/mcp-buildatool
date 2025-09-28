# Dynamic Toolbox Example: Remote API Fetch Tool

This example demonstrates creating a tool that can fetch data from any REST API.

## Example Tool Creation

```python
create_tool(
    name="fetch_json_api",
    description="Fetch JSON data from any REST API with support for headers and parameters",
    code='''
import requests
import json

def main(url, headers=None, params=None, method="GET", data=None):
    """Fetch data from a REST API"""
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers or {},
            params=params or {},
            json=data if data else None
        )
        response.raise_for_status()

        # Try to parse as JSON, fallback to text
        try:
            json_data = response.json()
        except:
            json_data = response.text

        return {
            "status_code": response.status_code,
            "data": json_data,
            "headers": dict(response.headers),
            "url": response.url
        }
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}
''',
    parameters={
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "API endpoint URL"
            },
            "headers": {
                "type": "object",
                "description": "HTTP headers (optional)"
            },
            "params": {
                "type": "object",
                "description": "URL query parameters (optional)"
            },
            "method": {
                "type": "string",
                "description": "HTTP method (GET, POST, PUT, DELETE)",
                "default": "GET"
            },
            "data": {
                "type": "object",
                "description": "JSON data for POST/PUT requests (optional)"
            }
        },
        "required": ["url"]
    }
)
```

## Usage Examples

```python
# Simple GET request
execute_tool("fetch_json_api", {"url": "https://api.github.com/users/octocat"})

# GET with headers and parameters
execute_tool("fetch_json_api", {
    "url": "https://api.example.com/data",
    "headers": {"Authorization": "Bearer your-token"},
    "params": {"limit": 10, "page": 1}
})

# POST request with data
execute_tool("fetch_json_api", {
    "url": "https://api.example.com/create",
    "method": "POST",
    "headers": {"Content-Type": "application/json"},
    "data": {"name": "test", "value": 123}
})
```

## Other Remote Fetch Examples

### Web Scraping Tool
```python
create_tool(
    name="scrape_webpage",
    description="Extract text content from any webpage",
    code='''
import requests
from bs4 import BeautifulSoup

def main(url, selector=None):
    """Scrape text from a webpage"""
    try:
        response = requests.get(url)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')

        if selector:
            elements = soup.select(selector)
            return [elem.get_text().strip() for elem in elements]
        else:
            return soup.get_text().strip()

    except Exception as e:
        return {"error": str(e)}
''',
    parameters={
        "type": "object",
        "properties": {
            "url": {"type": "string", "description": "Webpage URL"},
            "selector": {"type": "string", "description": "CSS selector (optional)"}
        },
        "required": ["url"]
    }
)
```

### RSS Feed Reader
```python
create_tool(
    name="read_rss_feed",
    description="Parse RSS/Atom feeds and extract articles",
    code='''
import requests
import xml.etree.ElementTree as ET
from datetime import datetime

def main(feed_url, limit=10):
    """Read and parse RSS feed"""
    try:
        response = requests.get(feed_url)
        response.raise_for_status()

        root = ET.fromstring(response.content)

        items = []
        for item in root.findall('.//item')[:limit]:
            title = item.find('title')
            link = item.find('link')
            description = item.find('description')
            pub_date = item.find('pubDate')

            items.append({
                "title": title.text if title is not None else "",
                "link": link.text if link is not None else "",
                "description": description.text if description is not None else "",
                "pub_date": pub_date.text if pub_date is not None else ""
            })

        return {"feed_url": feed_url, "items": items}

    except Exception as e:
        return {"error": str(e)}
''',
    parameters={
        "type": "object",
        "properties": {
            "feed_url": {"type": "string", "description": "RSS/Atom feed URL"},
            "limit": {"type": "integer", "description": "Max number of items", "default": 10}
        },
        "required": ["feed_url"]
    }
)
```

## Key Capabilities

- **Full network access** - HTTP/HTTPS requests work
- **Library support** - Can use requests, BeautifulSoup, etc.
- **Error handling** - Tools should handle exceptions gracefully
- **Flexible parameters** - Support optional parameters with defaults
- **Rich return data** - Return structured data with status info
- **30-second timeout** - Enough for most API calls
- **File operations** - Can save downloaded data to files