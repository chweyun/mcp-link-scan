"""
Link type detection utilities
"""
from enum import Enum
from urllib.parse import urlparse


class LinkType(Enum):
    """Link type enumeration"""
    YOUTUBE = "youtube"
    INSTAGRAM_REELS = "instagram_reels"
    INSTAGRAM_VIDEO = "instagram_video"
    TEXT = "text"
    UNKNOWN = "unknown"


def detect_link_type(url: str) -> LinkType:
    """
    Detect the type of link
    
    Args:
        url: URL to detect
        
    Returns:
        LinkType: Detected link type
    """
    if not url:
        return LinkType.UNKNOWN
    
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    # YouTube detection
    if 'youtube.com' in domain or 'youtu.be' in domain:
        return LinkType.YOUTUBE
    
    # Instagram Reels/Videos detection
    if 'instagram.com' in domain or 'instagr.am' in domain:
        if '/reel/' in parsed.path or '/reels/' in parsed.path:
            return LinkType.INSTAGRAM_REELS
        if '/p/' in parsed.path or '/tv/' in parsed.path:
            # Could be video or image, but we'll treat as video
            return LinkType.INSTAGRAM_VIDEO
    
    # Default to text content (blogs, articles, etc.)
    return LinkType.TEXT


def is_video_link(link_type: LinkType) -> bool:
    """
    Check if link type is a video link
    
    Args:
        link_type: LinkType to check
        
    Returns:
        bool: True if video link, False otherwise
    """
    return link_type in [
        LinkType.YOUTUBE,
        LinkType.INSTAGRAM_REELS,
        LinkType.INSTAGRAM_VIDEO
    ]

