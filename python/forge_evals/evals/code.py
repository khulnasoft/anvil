"""Code evaluation task."""

import re
from typing import Dict, Any, List, Optional

from .base import BaseEval, EvalSample, ChatMessage, ModelResponse


class CodeEval(BaseEval):
    """Code generation and evaluation task."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.language = config.get("language", "python")
        self.require_tests = config.get("require_tests", False)
        self.max_lines = config.get("max_lines", None)
        self.allow_imports = config.get("allow_imports", True)
    
    def prepare_messages(self, sample: EvalSample) -> List[ChatMessage]:
        """Prepare chat messages for code generation task."""
        question = sample.question
        
        # Build instructions based on configuration
        instructions = f"Write {self.language} code to solve the following problem."
        
        if not self.allow_imports:
            instructions += " Do not use any external imports or libraries."
        
        if self.require_tests:
            instructions += " Include unit tests to verify your solution."
        
        if self.max_lines:
            instructions += f" Keep the solution under {self.max_lines} lines."
        
        system_msg = ChatMessage(role="system", content=instructions)
        user_msg = ChatMessage(role="user", content=question)
        
        return [system_msg, user_msg]
    
    def parse_response(self, response: ModelResponse, sample: EvalSample) -> Dict[str, Any]:
        """Parse model response to extract code."""
        content = response.content.strip()
        
        # Extract code blocks
        code_blocks = self._extract_code_blocks(content)
        
        # Use the first code block if available, otherwise use entire response
        code = code_blocks[0] if code_blocks else content
        
        # Validate code
        validation_result = self._validate_code(code)
        
        return {
            "code": code,
            "code_blocks": code_blocks,
            "language": self.language,
            "line_count": len(code.split('\n')),
            "validation": validation_result,
            "raw_response": content,
        }
    
    def _extract_code_blocks(self, content: str) -> List[str]:
        """Extract code blocks from response."""
        # Look for fenced code blocks
        pattern = r'```(?:' + self.language + r')?\n(.*?)\n```'
        matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
        
        if matches:
            return matches
        
        # Look for inline code or other patterns
        # This is a simple fallback - could be made more sophisticated
        lines = content.split('\n')
        code_lines = []
        in_code = False
        
        for line in lines:
            if line.strip().startswith('```'):
                in_code = not in_code
                continue
            if in_code or self._looks_like_code(line):
                code_lines.append(line)
        
        return ['\n'.join(code_lines)] if code_lines else []
    
    def _looks_like_code(self, line: str) -> bool:
        """Simple heuristic to determine if a line looks like code."""
        line = line.strip()
        if not line:
            return False
        
        # Common code patterns
        code_patterns = [
            r'^def\s+\w+\s*\(',  # Function definition
            r'^class\s+\w+\s*[:\(]',  # Class definition
            r'^import\s+\w+',  # Import statement
            r'^from\s+\w+\s+import',  # From import
            r'^\w+\s*=\s*',  # Assignment
            r'^if\s+.*:',  # If statement
            r'^for\s+.*:',  # For loop
            r'^while\s+.*:',  # While loop
            r'^return\s+',  # Return statement
            r'^print\s*\(',  # Print statement
        ]
        
        for pattern in code_patterns:
            if re.match(pattern, line):
                return True
        
        return False
    
    def _validate_code(self, code: str) -> Dict[str, Any]:
        """Basic code validation."""
        issues = []
        
        # Check line count
        if self.max_lines:
            line_count = len(code.split('\n'))
            if line_count > self.max_lines:
                issues.append(f"Code exceeds maximum line count: {line_count} > {self.max_lines}")
        
        # Check for imports if not allowed
        if not self.allow_imports:
            import_patterns = [r'import\s+\w+', r'from\s+\w+\s+import']
            for pattern in import_patterns:
                if re.search(pattern, code):
                    issues.append("Code contains imports when they are not allowed")
                    break
        
        # Language-specific validation could be added here
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
        }
