import logging
import trafilatura
import requests
from typing import Optional

def get_website_text_content(url: str) -> Optional[str]:
    """
    This function takes a url and returns the main text content of the website.
    The text content is extracted using trafilatura and easier to understand.
    """
    try:
        logging.debug(f"Fetching content from URL: {url}")
        # Send a request to the website
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            logging.error(f"Failed to download content from {url}")
            return None
            
        text = trafilatura.extract(downloaded)
        if not text:
            logging.error(f"Failed to extract text content from {url}")
            return None
            
        return text
    except Exception as e:
        logging.error(f"Error getting website content: {str(e)}")
        return None

def get_destination_info(destination_name: str) -> Optional[str]:
    """
    Get information about a destination from Wikitravel or similar free sources.
    """
    try:
        # Try to get information from Wikitravel
        destination_query = destination_name.replace(" ", "_")
        url = f"https://wikitravel.org/wiki/{destination_query}"
        
        content = get_website_text_content(url)
        if content:
            return content
            
        # Try alternative source if Wikitravel fails
        search_query = f"{destination_name} travel guide"
        search_url = f"https://duckduckgo.com/html/?q={search_query.replace(' ', '+')}"
        
        # Get search results
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(search_url, headers=headers)
        
        if response.status_code == 200:
            # Find a relevant result and get its content
            # This is a simplified approach - actual implementation would parse the search results
            # For now, just return a message that we couldn't find specific info
            return f"Information about {destination_name} was not found on travel guide websites."
        
        return None
    except Exception as e:
        logging.error(f"Error getting destination info: {str(e)}")
        return None

def get_travel_tips(destination: str) -> Optional[str]:
    """
    Get travel tips for a specific destination using free web sources.
    """
    try:
        search_query = f"{destination} travel tips safety advice"
        search_url = f"https://www.wikivoyage.org/wiki/{destination.replace(' ', '_')}"
        
        content = get_website_text_content(search_url)
        if content:
            # Extract sections related to safety, transportation, etc.
            return content
            
        # Try alternative source
        alt_url = f"https://en.wikivoyage.org/wiki/{destination.replace(' ', '_')}"
        alt_content = get_website_text_content(alt_url)
        
        if alt_content:
            return alt_content
            
        return f"No specific travel tips found for {destination}. Please check official travel advisories."
    except Exception as e:
        logging.error(f"Error getting travel tips: {str(e)}")
        return None