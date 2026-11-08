# -*- coding: utf-8 -*-
"""
Builds and loads modules from ModuleTemplates.
"""
from pathlib import Path
import importlib.util
import sys
import tempfile
import shutil
import uuid

from mfwsi.design.code_generator import CodeGenerator

class ModuleBuilder:
    """Factory for generating and loading modules from templates."""

    @classmethod
    def build(cls, template: 'ModuleTemplate', is_temp: bool = False, output_dir: Path = None) -> type:
        """
        Main entry point for building a module.
        Generates code, writes to file, and imports it.
        """
        class_name = template.class_name
        
        # 1. Determine output directory
        if is_temp:
            base_dir = Path(tempfile.mkdtemp())
        elif output_dir is not None:
            # If an explicit output_dir is provided (e.g., in tests), use it.
            base_dir = Path(output_dir) / template.category
        else:
            # Default to project_root/modulelib/<category>
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            base_dir = project_root / "modulelib" / template.category
            
        module_dir = base_dir / class_name.lower()
        module_dir.mkdir(parents=True, exist_ok=True)
        
        # Ensure __init__.py exists at both category and module levels
        (module_dir / "__init__.py").touch()
        (base_dir / "__init__.py").touch()
        
        # 2. Generate and save source code
        source_code = CodeGenerator.generate(template)
        file_path = module_dir / "module.py"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(source_code)
            
        # 3. Dynamically load the class from the file
        cls = cls._load_class_from_file(module_dir, class_name)
            
        return cls

    @classmethod
    def _load_class_from_file(cls, module_dir: Path, class_name: str) -> type:
        """
        Load the generated module class from disk using the centralized module_loader.
        
        This ensures that classes are loaded into the global cache, preventing 
        the same file from being loaded twice and causing identity conflicts 
        (e.g., failing `isinstance` checks).
        """
        from mfwsi.utils.module_loader import _load_classes_from_file

        file_path = module_dir / "module.py"
        
        if not file_path.exists():
            raise ImportError(f"Could not load module from {file_path}. File not found.")
            
        # Clean up __pycache__ to ensure the newly generated code is loaded
        pycache_dir = module_dir / "__pycache__"
        if pycache_dir.exists():
            try:
                shutil.rmtree(pycache_dir)
            except Exception:
                pass

        # Load classes via the centralized loader to utilize the cache
        classes = _load_classes_from_file(file_path, force_reload=True)
        if class_name not in classes:
            raise ImportError(f"Class '{class_name}' not found in {file_path}")
            
        return classes[class_name]