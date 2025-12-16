"""UI pages for Snowpack Streamlit app."""

from pages.installed_demos import show_installed_demos
from pages.demo_browser import show_demo_browser
from pages.demo_preview import show_demo_preview_page
from pages.add_demo import show_add_demo
from pages.validate_manifest import show_validate_manifest
from pages.settings import show_settings

__all__ = [
    'show_installed_demos',
    'show_demo_browser',
    'show_demo_preview_page',
    'show_add_demo',
    'show_validate_manifest',
    'show_settings',
]
