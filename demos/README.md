# Demos Working Directory

This folder is a **working directory** for demos that can be deployed through the Snowpack. 

**Contents of this folder are NOT tracked in Git** (except this README).

## How to Use

1. **Clone/copy demo repositories** into this folder
2. Each demo should have a `demo_manifest.yml` at its root
3. Use the Snowpack's "Add Demo" → "Local Directory" feature to install

## Demo Structure

Each demo folder should follow this structure:

```
demo-name/
├── demo_manifest.yml      # Required: Demo metadata and installation steps
├── README.md              # Recommended: Demo documentation
├── scripts/
│   ├── setup.sql          # SQL setup scripts
│   └── cleanup.sql        # SQL cleanup scripts (optional)
├── app/                   # Streamlit app (if applicable)
│   ├── streamlit_app.py
│   └── environment.yml
└── data/                  # Sample data files (optional)
    └── sample.csv
```

## Getting Demo Templates

- Check the `schemas/` folder for `demo_manifest.yml` schema and examples
- See `docs/CONVERSION_GUIDE.md` for converting existing projects to demos

## Sources for Demos

Demos can come from:
- **Git repositories** - Clone directly into this folder
- **ZIP files** - Extract into this folder
- **Snowflake stages** - Download and extract here
- **Snowflake Git integration** - Use Snowpack's Git features



