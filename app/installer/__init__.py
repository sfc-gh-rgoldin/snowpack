"""Demo installation, uninstallation, and related operations."""

from installer.database_objects import create_database_objects
from installer.file_ops import extract_zip_to_stage, read_file_from_stage
from installer.sql_executor import execute_setup_script
from installer.streamlit_deployer import deploy_streamlit_apps
from installer.zip_installer import install_demo_from_zip
from installer.directory_installer import install_demo_from_directory
from installer.git_installer import install_demo_from_git, upgrade_demo_from_git
from installer.uninstaller import uninstall_demo
from installer.demo_discovery import get_available_demos

__all__ = [
    'create_database_objects',
    'extract_zip_to_stage',
    'read_file_from_stage',
    'execute_setup_script',
    'deploy_streamlit_apps',
    'install_demo_from_zip',
    'install_demo_from_directory',
    'install_demo_from_git',
    'upgrade_demo_from_git',
    'uninstall_demo',
    'get_available_demos',
]
