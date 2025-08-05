# dbt-test-suggester-demo
AI-powered data quality test suggestions for dbt models

Input: Python dbt model with minimal tests 

Output: Comprehensive YAML test configuration ready to copy-paste

# What It Does?
Analyzes Python schema classes using AST parsing 

Detects missing data quality tests based on field names and types

Suggests intelligent tests (email validation, not_null, unique constraints)

Generates copy-paste YAML configuration for dbt models

Democratizes expert-level testing knowledge across teams

# Getting Started

# Prerequisites
Python 3.8+
dbt Python models

# Installation
git clone https://github.com/YOUR_USERNAME/dbt-test-suggester-demo.git
cd dbt-test-suggester-demo

# Usage
# Analyze a single model
python py_test_suggester.py path/to/your/model.py

# Example with sample data
python py_test_suggester.py sample_models/coaching_providers.py
