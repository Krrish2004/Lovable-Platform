"""
Management command to generate React components using AI.
"""

import os
import json
from django.core.management.base import BaseCommand
from django.conf import settings
from apps.ai_engine.services import AIService


class Command(BaseCommand):
    help = 'Generate React components using AI'

    def add_arguments(self, parser):
        parser.add_argument(
            'component_name',
            type=str,
            help='Name of the component to generate'
        )
        parser.add_argument(
            '--description',
            type=str,
            default='',
            help='Description of what the component should do'
        )
        parser.add_argument(
            '--props',
            type=str,
            default='',
            help='JSON string of expected props (e.g., \'{"title": "string", "onClick": "function"}\')'
        )
        parser.add_argument(
            '--style',
            choices=['material-ui', 'tailwind', 'styled-components', 'css-modules'],
            default='material-ui',
            help='Styling approach to use'
        )
        parser.add_argument(
            '--typescript',
            action='store_true',
            help='Generate TypeScript component'
        )
        parser.add_argument(
            '--functional',
            action='store_true',
            default=True,
            help='Generate functional component (default)'
        )
        parser.add_argument(
            '--output',
            type=str,
            default='./generated_components',
            help='Output directory for generated files'
        )

    def handle(self, *args, **options):
        component_name = options['component_name']
        description = options['description']
        props_str = options['props']
        style = options['style']
        is_typescript = options['typescript']
        is_functional = options['functional']
        output_dir = options['output']

        # Parse props if provided
        props = {}
        if props_str:
            try:
                props = json.loads(props_str)
            except json.JSONDecodeError:
                self.stdout.write(
                    self.style.ERROR('Invalid props JSON format')
                )
                return

        # Generate component
        ai_service = AIService()
        
        try:
            result = self.generate_component(
                ai_service,
                component_name,
                description,
                props,
                style,
                is_typescript,
                is_functional
            )
            
            # Save generated files
            self.save_component_files(result, output_dir, component_name, is_typescript)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully generated {component_name} component in {output_dir}'
                )
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to generate component: {str(e)}')
            )

    def generate_component(self, ai_service, name, description, props, style, is_typescript, is_functional):
        """Generate React component using AI"""
        
        # Build the prompt
        prompt = self.build_component_prompt(
            name, description, props, style, is_typescript, is_functional
        )
        
        # Call AI service
        response = ai_service.generate_code(
            prompt=prompt,
            language='typescript' if is_typescript else 'javascript',
            framework='React'
        )
        
        return self.parse_ai_response(response)

    def build_component_prompt(self, name, description, props, style, is_typescript, is_functional):
        """Build AI prompt for component generation"""
        
        component_type = "functional" if is_functional else "class"
        file_extension = "tsx" if is_typescript else "jsx"
        
        prompt = f"""Generate a React {component_type} component with the following specifications:

Component Name: {name}
Description: {description or f"A {name} component"}
File Extension: .{file_extension}
Styling: {style}

"""
        
        if props:
            prompt += f"Props Interface:\n"
            for prop_name, prop_type in props.items():
                prompt += f"- {prop_name}: {prop_type}\n"
            prompt += "\n"

        prompt += f"""Requirements:
1. Use modern React best practices
2. Include proper TypeScript types (if TypeScript)
3. Add comprehensive JSDoc comments
4. Include error boundaries where appropriate
5. Use {style} for styling
6. Make the component accessible (ARIA attributes)
7. Include proper prop validation
8. Add loading and error states if applicable
9. Use React hooks appropriately
10. Include a default export

Styling Guidelines:
"""

        if style == 'material-ui':
            prompt += """- Use Material-UI components and theming
- Import components from '@mui/material'
- Use sx prop for custom styling
- Follow Material Design principles
"""
        elif style == 'tailwind':
            prompt += """- Use Tailwind CSS classes
- Follow utility-first approach
- Use responsive design classes
- Implement dark mode support
"""
        elif style == 'styled-components':
            prompt += """- Use styled-components for styling
- Create styled component definitions
- Use theme props if applicable
- Follow CSS-in-JS best practices
"""
        elif style == 'css-modules':
            prompt += """- Use CSS modules for styling
- Create a separate .module.css file
- Use camelCase for class names
- Scope styles to the component
"""

        prompt += f"""
Please generate:
1. The main component file ({name}.{file_extension})
2. A separate CSS/styling file if needed
3. A Storybook story file ({name}.stories.{file_extension})
4. A test file ({name}.test.{file_extension})
5. An index.{file_extension} file for clean imports

Format the response as JSON with this structure:
{{
    "component": {{
        "filename": "{name}.{file_extension}",
        "content": "// component code here"
    }},
    "styles": {{
        "filename": "styles filename",
        "content": "// styles here"
    }},
    "story": {{
        "filename": "{name}.stories.{file_extension}",
        "content": "// storybook story here"
    }},
    "test": {{
        "filename": "{name}.test.{file_extension}",
        "content": "// test code here"
    }},
    "index": {{
        "filename": "index.{file_extension}",
        "content": "// export statements"
    }}
}}

Ensure all code follows best practices and is production-ready.
"""
        
        return prompt

    def parse_ai_response(self, response):
        """Parse AI response and extract generated files"""
        try:
            # Try to parse JSON response
            if isinstance(response, str):
                # Look for JSON in the response
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    # Fallback: parse as plain text
                    return self.parse_text_response(response)
            else:
                return response
        except json.JSONDecodeError:
            return self.parse_text_response(response)

    def parse_text_response(self, response):
        """Parse plain text response into file structure"""
        # Simple fallback parsing
        return {
            "component": {
                "filename": "Component.tsx",
                "content": response
            }
        }

    def save_component_files(self, result, output_dir, component_name, is_typescript):
        """Save generated files to disk"""
        
        # Create output directory
        component_dir = os.path.join(output_dir, component_name)
        os.makedirs(component_dir, exist_ok=True)
        
        # Save each file
        for file_type, file_data in result.items():
            if isinstance(file_data, dict) and 'filename' in file_data and 'content' in file_data:
                file_path = os.path.join(component_dir, file_data['filename'])
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(file_data['content'])
                
                self.stdout.write(f'Created: {file_path}')

    def get_template_examples(self):
        """Get example templates for common component patterns"""
        return {
            'button': {
                'description': 'A reusable button component with variants',
                'props': {
                    'children': 'React.ReactNode',
                    'variant': '"primary" | "secondary" | "outline"',
                    'size': '"small" | "medium" | "large"',
                    'disabled': 'boolean',
                    'onClick': '() => void'
                }
            },
            'modal': {
                'description': 'A modal dialog component with backdrop',
                'props': {
                    'open': 'boolean',
                    'onClose': '() => void',
                    'title': 'string',
                    'children': 'React.ReactNode'
                }
            },
            'form': {
                'description': 'A form component with validation',
                'props': {
                    'onSubmit': '(data: any) => void',
                    'validationSchema': 'object',
                    'initialValues': 'object'
                }
            },
            'table': {
                'description': 'A data table component with sorting and filtering',
                'props': {
                    'data': 'any[]',
                    'columns': 'ColumnDef[]',
                    'onSort': '(field: string, direction: "asc" | "desc") => void',
                    'onFilter': '(filters: any) => void'
                }
            }
        } 