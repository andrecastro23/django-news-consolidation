"""Sphinx configuration for the Newsroom Django project."""

import os
import sys

import django

sys.path.insert(0, os.path.abspath(".."))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "news_project.settings")
os.environ.setdefault("DJANGO_USE_SQLITE", "1")
django.setup()

project = "Newsroom Documentation"
copyright = "2026, Andre Castro"
author = "Andre Castro"
release = "1.0"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]

