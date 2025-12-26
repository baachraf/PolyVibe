"""
Enhanced Vue SFC (Single File Component) Parser
Extracts structured information from Vue files for better indexing and search.
"""

import re
from typing import Dict, List, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class VueParser:
    """Parser for Vue Single File Components with support for Vue 2 and Vue 3 syntax."""

    def __init__(self):
        self.template_pattern = re.compile(r'<template[^>]*>(.*?)</template>', re.DOTALL)
        self.script_pattern = re.compile(r'<script[^>]*>(.*?)</script>', re.DOTALL)
        self.style_pattern = re.compile(r'<style([^>]*)>(.*?)</style>', re.DOTALL)

    def parse(self, content: str, filepath: str) -> Dict[str, Any]:
        """
        Parse a Vue SFC and extract structured information.

        Returns a dictionary with:
        - component_name: Extracted or inferred component name
        - template: Template content
        - template_elements: List of HTML elements used
        - script: Script content
        - props: List of prop names
        - emits: List of emitted events
        - data_properties: List of data/ref properties
        - computed: List of computed property names
        - methods: List of method names
        - functions: List of function definitions with code
        - imports: List of imported modules/components
        - lifecycle_hooks: List of lifecycle hooks used
        - styles: List of style blocks with metadata
        - setup_syntax: Boolean indicating if using Composition API
        """
        result = {
            'component_name': self._extract_component_name(content, filepath),
            'template': None,
            'template_elements': [],
            'script': None,
            'props': [],
            'emits': [],
            'data_properties': [],
            'computed': [],
            'methods': [],
            'functions': [],
            'imports': [],
            'lifecycle_hooks': [],
            'styles': [],
            'setup_syntax': False,
            'watchers': [],
            'directives': [],
            'components_used': []
        }

        # Parse template
        template_match = self.template_pattern.search(content)
        if template_match:
            result['template'] = template_match.group(1).strip()
            result['template_elements'] = self._extract_template_elements(result['template'])
            result['directives'] = self._extract_vue_directives(result['template'])
            result['components_used'] = self._extract_components_used(result['template'])

        # Parse script
        script_match = self.script_pattern.search(content)
        if script_match:
            result['script'] = script_match.group(1).strip()
            script_type = self._detect_script_type(result['script'])

            if script_type == 'setup':
                result['setup_syntax'] = True
                self._parse_composition_api(result['script'], result)
            else:
                self._parse_options_api(result['script'], result)

            result['imports'] = self._extract_imports(result['script'])
            result['functions'] = self._extract_functions(result['script'], filepath)

        # Parse styles
        style_matches = self.style_pattern.finditer(content)
        for match in style_matches:
            attrs = match.group(1)
            style_content = match.group(2).strip()
            result['styles'].append({
                'content': style_content,
                'scoped': 'scoped' in attrs,
                'lang': self._extract_lang_attr(attrs)
            })

        return result

    def _extract_component_name(self, content: str, filepath: str) -> str:
        """Extract component name from name property or filename."""
        # Try to find name property
        name_match = re.search(r'name\s*:\s*["\']([^"\']+)["\']', content)
        if name_match:
            return name_match.group(1)

        # Try to find defineComponent with name
        define_match = re.search(r'defineComponent\s*\(\s*\{\s*name\s*:\s*["\']([^"\']+)["\']', content)
        if define_match:
            return define_match.group(1)

        # Fall back to filename
        return Path(filepath).stem

    def _extract_template_elements(self, template: str) -> List[str]:
        """Extract unique HTML/Vue element tags from template."""
        elements = set()
        # Match opening tags
        tag_pattern = re.compile(r'<([a-zA-Z][\w-]*)')
        for match in tag_pattern.finditer(template):
            elements.add(match.group(1))
        return sorted(list(elements))

    def _extract_vue_directives(self, template: str) -> List[str]:
        """Extract Vue directives used in template."""
        directives = set()
        # Match v-* directives
        directive_pattern = re.compile(r'\s(v-[\w-]+|@[\w-]+|:[\w-]+)')
        for match in directive_pattern.finditer(template):
            directive = match.group(1)
            # Normalize shorthand
            if directive.startswith('@'):
                directives.add('v-on')
            elif directive.startswith(':'):
                directives.add('v-bind')
            else:
                directives.add(directive.split('.')[0].split('=')[0])
        return sorted(list(directives))

    def _extract_components_used(self, template: str) -> List[str]:
        """Extract custom component names from template (PascalCase or kebab-case)."""
        components = set()
        # Match PascalCase components
        pascal_pattern = re.compile(r'<([A-Z][a-zA-Z0-9]*)')
        for match in pascal_pattern.finditer(template):
            components.add(match.group(1))
        # Match kebab-case components (with at least one hyphen)
        kebab_pattern = re.compile(r'<([a-z]+-[a-z-]+)')
        for match in kebab_pattern.finditer(template):
            components.add(match.group(1))
        return sorted(list(components))

    def _detect_script_type(self, script: str) -> str:
        """Detect if script uses setup syntax or options API."""
        if '<script setup' in script or 'setup>' in script[:100]:
            return 'setup'
        return 'options'

    def _parse_options_api(self, script: str, result: Dict[str, Any]):
        """Parse Options API syntax."""
        # Extract props
        props_match = re.search(r'props\s*:\s*(\{[^}]*\}|\[[^\]]*\])', script, re.DOTALL)
        if props_match:
            props_content = props_match.group(1)
            # Extract prop names from object keys or array items
            prop_names = re.findall(r'["\']?(\w+)["\']?\s*:', props_content)
            if not prop_names:
                prop_names = re.findall(r'["\'](\w+)["\']', props_content)
            result['props'] = prop_names

        # Extract emits
        emits_match = re.search(r'emits\s*:\s*\[([^\]]*)\]', script)
        if emits_match:
            emits_content = emits_match.group(1)
            result['emits'] = re.findall(r'["\'](\w+)["\']', emits_content)

        # Extract data properties
        data_match = re.search(r'data\s*\(\s*\)\s*\{[^}]*return\s*\{([^}]*)\}', script, re.DOTALL)
        if data_match:
            data_content = data_match.group(1)
            result['data_properties'] = re.findall(r'(\w+)\s*:', data_content)

        # Extract computed properties
        computed_match = re.search(r'computed\s*:\s*\{([^}]*)\}', script, re.DOTALL)
        if computed_match:
            computed_content = computed_match.group(1)
            result['computed'] = re.findall(r'(\w+)\s*\(', computed_content)

        # Extract methods
        methods_match = re.search(r'methods\s*:\s*\{([^}]*)\}', script, re.DOTALL)
        if methods_match:
            methods_content = methods_match.group(1)
            result['methods'] = re.findall(r'(\w+)\s*\([^)]*\)', methods_content)

        # Extract watchers
        watch_match = re.search(r'watch\s*:\s*\{([^}]*)\}', script, re.DOTALL)
        if watch_match:
            watch_content = watch_match.group(1)
            result['watchers'] = re.findall(r'["\']?(\w+)["\']?\s*:', watch_content)

        # Extract lifecycle hooks
        lifecycle_hooks = ['beforeCreate', 'created', 'beforeMount', 'mounted',
                           'beforeUpdate', 'updated', 'beforeDestroy', 'destroyed',
                           'beforeUnmount', 'unmounted', 'activated', 'deactivated']
        for hook in lifecycle_hooks:
            if re.search(rf'{hook}\s*\(', script):
                result['lifecycle_hooks'].append(hook)

    def _parse_composition_api(self, script: str, result: Dict[str, Any]):
        """Parse Composition API (script setup) syntax."""
        # Extract defineProps
        props_match = re.search(r'defineProps<[^>]+>|defineProps\s*\(\s*\{([^}]*)\}', script, re.DOTALL)
        if props_match:
            if '<' in props_match.group(0):
                # TypeScript interface
                ts_props = re.findall(r'(\w+)\s*[?:]', props_match.group(0))
                result['props'] = ts_props
            else:
                props_content = props_match.group(1) if props_match.group(1) else props_match.group(0)
                result['props'] = re.findall(r'(\w+)\s*:', props_content)

        # Extract defineEmits
        emits_match = re.search(r'defineEmits<[^>]+>|defineEmits\s*\(\s*\[([^\]]*)\]', script)
        if emits_match:
            if '<' in emits_match.group(0):
                # TypeScript type
                ts_emits = re.findall(r'["\'](\w+)["\']', emits_match.group(0))
                result['emits'] = ts_emits
            else:
                emits_content = emits_match.group(1) if emits_match.group(1) else emits_match.group(0)
                result['emits'] = re.findall(r'["\'](\w+)["\']', emits_content)

        # Extract ref/reactive declarations
        ref_pattern = re.compile(r'(?:const|let)\s+(\w+)\s*=\s*(?:ref|reactive|computed)\s*\(')
        result['data_properties'] = [match.group(1) for match in ref_pattern.finditer(script)]

        # Extract computed properties
        computed_pattern = re.compile(r'const\s+(\w+)\s*=\s*computed\s*\(')
        result['computed'] = [match.group(1) for match in computed_pattern.finditer(script)]

        # Extract watch/watchEffect
        watch_pattern = re.compile(r'watch(?:Effect)?\s*\(\s*(?:\(\s*\)\s*=>)?\s*(\w+)')
        result['watchers'] = [match.group(1) for match in watch_pattern.finditer(script)]

        # Extract lifecycle hooks (onMounted, onUpdated, etc.)
        lifecycle_pattern = re.compile(
            r'on(Mounted|Updated|Unmounted|BeforeMount|BeforeUpdate|BeforeUnmount|Activated|Deactivated)\s*\(')
        result['lifecycle_hooks'] = [f'on{match.group(1)}' for match in lifecycle_pattern.finditer(script)]

    def _extract_imports(self, script: str) -> List[str]:
        """Extract import statements."""
        imports = []
        import_pattern = re.compile(r'import\s+(?:\{[^}]+\}|[\w]+|\*\s+as\s+[\w]+)\s+from\s+["\']([^"\']+)["\']')
        for match in import_pattern.finditer(script):
            imports.append(match.group(1))
        return imports

    def _extract_functions(self, script: str, filepath: str) -> List[Dict[str, str]]:
        """Extract function definitions with their code."""
        functions = []

        # Regular function declarations
        func_pattern = re.compile(
            r'(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*(?::\s*[^{]+)?\s*\{',
            re.MULTILINE
        )

        for match in func_pattern.finditer(script):
            func_name = match.group(1)
            start_pos = match.start()

            # Find the complete function body
            func_code = self._extract_block(script, match.end() - 1)
            if func_code:
                functions.append({
                    'name': func_name,
                    'type': 'function',
                    'code': script[start_pos:match.end() + len(func_code)]
                })

        # Arrow functions assigned to const/let
        arrow_pattern = re.compile(
            r'(?:const|let)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*(?::\s*[^=]+)?\s*=>',
            re.MULTILINE
        )

        for match in arrow_pattern.finditer(script):
            func_name = match.group(1)
            start_pos = match.start()
            arrow_pos = script.find('=>', match.end() - 2)

            if arrow_pos != -1:
                # Check if it's a block arrow function or expression
                after_arrow = script[arrow_pos + 2:].lstrip()
                if after_arrow.startswith('{'):
                    func_code = self._extract_block(script, arrow_pos + 2 + after_arrow.index('{'))
                    if func_code:
                        functions.append({
                            'name': func_name,
                            'type': 'arrow_function',
                            'code': script[start_pos:arrow_pos + 2 + after_arrow.index('{') + len(func_code)]
                        })
                else:
                    # Expression arrow function - get until semicolon or newline
                    end_pos = arrow_pos + 2
                    depth = 0
                    in_string = False
                    string_char = None

                    while end_pos < len(script):
                        char = script[end_pos]

                        if in_string:
                            if char == string_char and script[end_pos - 1] != '\\':
                                in_string = False
                        elif char in '"\'`':
                            in_string = True
                            string_char = char
                        elif char in '({[':
                            depth += 1
                        elif char in ')}]':
                            depth -= 1
                        elif char in ';\n' and depth == 0:
                            break

                        end_pos += 1

                    functions.append({
                        'name': func_name,
                        'type': 'arrow_function',
                        'code': script[start_pos:end_pos]
                    })

        # Method definitions in objects
        method_pattern = re.compile(
            r'(\w+)\s*\([^)]*\)\s*(?::\s*[^{]+)?\s*\{',
            re.MULTILINE
        )

        # Only extract methods that are clearly in objects (have proper indentation)
        for match in method_pattern.finditer(script):
            method_name = match.group(1)

            # Skip if it's a keyword or common control structure
            if method_name in ['if', 'for', 'while', 'switch', 'catch', 'function']:
                continue

            start_pos = match.start()

            # Check if this looks like a method (has indentation before it)
            line_start = script.rfind('\n', 0, start_pos) + 1
            prefix = script[line_start:start_pos]

            if prefix.strip() == prefix or not prefix:
                continue  # Skip if no indentation

            func_code = self._extract_block(script, match.end() - 1)
            if func_code:
                functions.append({
                    'name': method_name,
                    'type': 'method',
                    'code': script[start_pos:match.end() + len(func_code)]
                })

        return functions

    def _extract_block(self, text: str, start_pos: int) -> str:
        """Extract a code block starting from an opening brace."""
        if start_pos >= len(text) or text[start_pos] != '{':
            return ""

        depth = 0
        pos = start_pos
        in_string = False
        string_char = None
        in_comment = False
        in_multiline_comment = False

        while pos < len(text):
            char = text[pos]

            # Handle comments
            if not in_string:
                if in_multiline_comment:
                    if char == '*' and pos + 1 < len(text) and text[pos + 1] == '/':
                        in_multiline_comment = False
                        pos += 2
                        continue
                elif in_comment:
                    if char == '\n':
                        in_comment = False
                    pos += 1
                    continue
                elif char == '/' and pos + 1 < len(text):
                    next_char = text[pos + 1]
                    if next_char == '/':
                        in_comment = True
                        pos += 2
                        continue
                    elif next_char == '*':
                        in_multiline_comment = True
                        pos += 2
                        continue

            # Handle strings
            if in_string:
                if char == string_char and text[pos - 1] != '\\':
                    in_string = False
            elif char in '"\'`':
                in_string = True
                string_char = char
            elif char == '{':
                depth += 1
            elif char == '}':
                depth -= 1
                if depth == 0:
                    return text[start_pos:pos + 1]

            pos += 1

        return text[start_pos:]

    def _extract_lang_attr(self, attrs: str) -> str:
        """Extract lang attribute from style tag attributes."""
        lang_match = re.search(r'lang\s*=\s*["\']([^"\']+)["\']', attrs)
        if lang_match:
            return lang_match.group(1)
        return 'css'


def test_vue_parser():
    """Test the Vue parser with sample content."""
    sample_vue = """
<template>
  <div class="hello">
    <h1>{{ msg }}</h1>
    <button @click="increment">Count: {{ count }}</button>
    <CustomComponent :prop="value" @update="handleUpdate" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import CustomComponent from './CustomComponent.vue'

const props = defineProps({
  msg: String,
  initialCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['update', 'change'])

const count = ref(props.initialCount)
const doubleCount = computed(() => count.value * 2)

function increment() {
  count.value++
  emit('update', count.value)
}

const handleUpdate = (value) => {
  console.log('Updated:', value)
}

onMounted(() => {
  console.log('Component mounted')
})
</script>

<style scoped lang="scss">
.hello {
  h1 {
    color: #42b983;
  }
}
</style>
    """

    parser = VueParser()
    result = parser.parse(sample_vue, 'TestComponent.vue')

    print("Component Name:", result['component_name'])
    print("Props:", result['props'])
    print("Emits:", result['emits'])
    print("Data Properties:", result['data_properties'])
    print("Computed:", result['computed'])
    print("Functions:", [f['name'] for f in result['functions']])
    print("Template Elements:", result['template_elements'])
    print("Directives:", result['directives'])
    print("Components Used:", result['components_used'])
    print("Setup Syntax:", result['setup_syntax'])
    print("Imports:", result['imports'])
    print("Lifecycle Hooks:", result['lifecycle_hooks'])


if __name__ == '__main__':
    test_vue_parser()