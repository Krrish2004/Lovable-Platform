"""
Common Utilities

Shared utility functions and helpers used across the application.
"""

import re
import secrets
import string
from typing import Any, Dict, List, Optional
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.text import slugify
from django.utils import timezone


def generate_random_string(length: int = 32, include_punctuation: bool = False) -> str:
    """
    Generate a cryptographically secure random string.
    
    Args:
        length: Length of the string to generate
        include_punctuation: Whether to include punctuation characters
        
    Returns:
        A random string of the specified length
    """
    alphabet = string.ascii_letters + string.digits
    if include_punctuation:
        alphabet += string.punctuation
    
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def generate_unique_slug(text: str, max_length: int = 50) -> str:
    """
    Generate a unique slug from text.
    
    Args:
        text: The text to convert to a slug
        max_length: Maximum length of the slug
        
    Returns:
        A URL-safe slug
    """
    slug = slugify(text)[:max_length]
    
    # Add timestamp if slug is empty or too short
    if len(slug) < 3:
        timestamp = str(int(timezone.now().timestamp()))
        slug = f"item-{timestamp}"
    
    return slug


def validate_email(email: str) -> bool:
    """
    Validate email address format.
    
    Args:
        email: Email address to validate
        
    Returns:
        True if email is valid, False otherwise
    """
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def send_templated_email(
    to_emails: List[str],
    template_name: str,
    context: Dict[str, Any],
    subject: str,
    from_email: Optional[str] = None
) -> bool:
    """
    Send a templated email.
    
    Args:
        to_emails: List of recipient email addresses
        template_name: Name of the email template
        context: Template context variables
        subject: Email subject
        from_email: Sender email address
        
    Returns:
        True if email was sent successfully, False otherwise
    """
    try:
        html_content = render_to_string(f'emails/{template_name}.html', context)
        text_content = render_to_string(f'emails/{template_name}.txt', context)
        
        send_mail(
            subject=subject,
            message=text_content,
            html_message=html_content,
            from_email=from_email or settings.DEFAULT_FROM_EMAIL,
            recipient_list=to_emails,
            fail_silently=False
        )
        return True
    except Exception as e:
        # Log the error in production
        print(f"Failed to send email: {e}")
        return False


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to be safe for filesystem storage.
    
    Args:
        filename: The filename to sanitize
        
    Returns:
        A sanitized filename
    """
    # Remove or replace dangerous characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove control characters
    filename = ''.join(char for char in filename if ord(char) >= 32)
    
    # Limit length
    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    if len(name) > 100:
        name = name[:100]
    
    return f"{name}.{ext}" if ext else name


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string (e.g., "1.5 MB")
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length of the result
        suffix: Suffix to add when truncating
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix 