import sys
from unittest.mock import MagicMock

# Mock missing modules to avoid import errors
mock_modules = [
    "dashscope",
    "langchain_chroma",
    "langchain_huggingface",
    "langchain_community",
    "langchain_community.document_loaders",
    "langchain_community.embeddings",
    "langchain_community.vectorstores",
    "langchain_openai",
    "langchain_text_splitters",
    "fitz",
]

for module_name in mock_modules:
    m = MagicMock()
    sys.modules[module_name] = m
    # Handle submodules
    if "." in module_name:
        parent, child = module_name.rsplit(".", 1)
        if parent in sys.modules:
            setattr(sys.modules[parent], child, m)

# Also mock BaseTool if it's causing issues, but let's try to use the real one first
# because we need it for inheritance.

from tools.data_analyzer import DataAnalyzerTool
import os

# Create tool instance
analyzer = DataAnalyzerTool()

# Test read_data
print("--- Testing read_data ---")
result = analyzer._execute(
    action="read_data", 
    file_path="data/sales_data.xlsx")
print(result)

# Check if data is loaded
if analyzer._data is not None:
    print("Data loaded successfully!")
    print(f"Shape: {analyzer._data.shape}")
else:
    print("Data NOT loaded.")

# Test other actions if data loaded
if analyzer._data is not None:
    print("\n--- Testing clean_data ---")
    print(analyzer._execute(action="clean_data"))
    
    print("\n--- Testing analyze ---")
    print(analyzer._execute(action="analyze"))
