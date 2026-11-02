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
    def build(cls, template: 'ModuleTemplate', is_temp: bool = False) -> type:
        """
        Main entry point for building a module.
        Generates code, writes to file, and imports it.
        """
        class_name = template.class_name
        
        # 1. Determine output directory
        if is_temp:
            base_dir = Path(tempfile.mkdtemp())
        else:
            base_dir = Path("modulelib")
            
        module_dir = base_dir / class_name.lower()
        module_dir.mkdir(parents=True, exist_ok=True)
        
        # 2. Generate and save source code
        source_code = CodeGenerator.generate(template)
        file_path = module_dir / "module.py"
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(source_code)
            
        # Create __init__.py for the package
        (module_dir / "__init__.py").touch()
        
        # 3. Save YAML template
        template.save_to_yaml(module_dir / "template.yaml")
        
        # 4. Dynamically load the class from the file
        cls = cls._load_class_from_file(module_dir, class_name)
        
        # 5. Cleanup temp dir if needed
        if is_temp:
            # Note: On Windows, you might not be able to delete immediately
            # because Python holds the file handle. In that case, rely on OS temp cleanup.
            pass
            
        return cls

    @classmethod
    def _load_class_from_file(cls, module_dir: Path, class_name: str) -> type:
        """Use importlib to load the generated module.py from disk."""
        file_path = module_dir / "module.py"
        
        if not file_path.exists():
            raise ImportError(f"Could not load module from {file_path}. File not found.")
            
        pycache_dir = module_dir / "__pycache__"
        if pycache_dir.exists():
            try:
                shutil.rmtree(pycache_dir)
            except Exception:
                pass

        project_root = Path(__file__).resolve().parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        module_name = f"dynamic_module_{class_name.lower()}_{uuid.uuid4().hex[:8]}"
            
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load module from {file_path}")
            
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
        
        return getattr(module, class_name)