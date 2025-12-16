"""Demo discovery functions for Snowpack."""

import os
from config import STAGING_AREA
from manifest.parser import parse_manifest
from installer.file_ops import read_file_from_stage


def _compare_versions(v1, v2):
    """Compare two version strings (e.g., '1.2.3' vs '1.2.4')."""
    try:
        parts1 = [int(x) for x in v1.split('.')]
        parts2 = [int(x) for x in v2.split('.')]
        
        for i in range(max(len(parts1), len(parts2))):
            p1 = parts1[i] if i < len(parts1) else 0
            p2 = parts2[i] if i < len(parts2) else 0
            if p1 > p2:
                return 1
            elif p1 < p2:
                return -1
        return 0
    except:
        return 0


def get_available_demos(session):
    """Get list of available demos from both stage and local directory."""
    demos_by_id = {}
    
    try:
        result = session.sql("LIST @SNOWPACK.STAGING.DEMOS").collect()
        demo_dirs = set()
        for row in result:
            file_path = row['name']
            if '/' in file_path:
                demo_dir = file_path.split('/')[0]
                demo_dirs.add(demo_dir)
        
        for demo_dir in demo_dirs:
            try:
                manifest_path = f"@SNOWPACK.STAGING.DEMOS/{demo_dir}/demo_manifest.yml"
                manifest_content = read_file_from_stage(session, manifest_path)
                if manifest_content:
                    manifest = parse_manifest(manifest_content)
                    if manifest:
                        demo_id = manifest.get('metadata', {}).get('demo_id', demo_dir)
                        version = manifest.get('metadata', {}).get('version', '0.0.0')
                        
                        if demo_id not in demos_by_id or _compare_versions(version, demos_by_id[demo_id]['version']) > 0:
                            demos_by_id[demo_id] = {
                                'source': 'stage',
                                'path': f"@SNOWPACK.STAGING.DEMOS/{demo_dir}",
                                'manifest': manifest,
                                'version': version
                            }
                        elif _compare_versions(version, demos_by_id[demo_id]['version']) == 0 and demos_by_id[demo_id]['source'] == 'local':
                            demos_by_id[demo_id] = {
                                'source': 'stage',
                                'path': f"@SNOWPACK.STAGING.DEMOS/{demo_dir}",
                                'manifest': manifest,
                                'version': version
                            }
            except Exception:
                pass
    except Exception:
        pass
    
    # Also check local demos directory
    demos_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'demos')
    if os.path.exists(demos_dir):
        for demo_name in os.listdir(demos_dir):
            demo_path = os.path.join(demos_dir, demo_name)
            if os.path.isdir(demo_path):
                manifest_file = os.path.join(demo_path, 'demo_manifest.yml')
                if os.path.exists(manifest_file):
                    try:
                        with open(manifest_file, 'r') as f:
                            manifest = parse_manifest(f.read())
                            if manifest:
                                demo_id = manifest.get('metadata', {}).get('demo_id', demo_name)
                                version = manifest.get('metadata', {}).get('version', '0.0.0')
                                
                                if demo_id not in demos_by_id or _compare_versions(version, demos_by_id[demo_id]['version']) > 0:
                                    demos_by_id[demo_id] = {
                                        'source': 'local',
                                        'path': demo_path,
                                        'manifest': manifest,
                                        'version': version
                                    }
                    except Exception:
                        pass
    
    return list(demos_by_id.values())

