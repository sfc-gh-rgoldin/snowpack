"""File operations for Snowpack."""

import os
import zipfile
import tempfile
import streamlit as st
from config import STAGING_AREA


def extract_zip_to_stage(session, zip_file, demo_id):
    """Extract zip file and upload contents to Snowflake stage."""
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            with zipfile.ZipFile(zip_file, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            uploaded_files = []
            for root, dirs, files in os.walk(temp_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, temp_dir)
                    
                    relative_dir = os.path.dirname(relative_path)
                    if relative_dir:
                        target_stage = f"{STAGING_AREA}/{demo_id}/{relative_dir}/"
                    else:
                        target_stage = f"{STAGING_AREA}/{demo_id}/"
                    
                    session.file.put(
                        file_path,
                        target_stage,
                        auto_compress=False,
                        overwrite=True
                    )
                    uploaded_files.append(relative_path)
            
            return uploaded_files
    except Exception as e:
        st.error(f"Failed to extract and upload zip: {str(e)}")
        return None


def read_file_from_stage(session, stage_path):
    """Read a file from a Snowflake stage without losing commas in lines.

    Prefer downloading the file via GET to a temp directory, then reading it
    locally. If GET is not permitted, fall back to selecting the staged file
    using a safe CSV file format with a tab delimiter so each full line is
    returned in $1 without splitting on commas.
    """
    # Primary path: download the exact file to a temp dir and read it
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            session.file.get(stage_path, tmp_dir)
            for root, _, files in os.walk(tmp_dir):
                for file_name in files:
                    local_path = os.path.join(root, file_name)
                    try:
                        with open(local_path, 'r', encoding='utf-8') as f:
                            return f.read()
                    except Exception:
                        continue
    except Exception:
        pass

    # Fallback path: SELECT with a file format that does not split on commas
    try:
        result = session.sql(
            f"SELECT $1 FROM {stage_path} (FILE_FORMAT => (TYPE => 'CSV', FIELD_DELIMITER => '\\t', SKIP_HEADER => 0, FIELD_OPTIONALLY_ENCLOSED_BY => ''))"
        ).collect()
        if result:
            content_lines = [row[0] for row in result if row[0] is not None]
            return '\n'.join(content_lines)
        return None
    except Exception:
        return None

