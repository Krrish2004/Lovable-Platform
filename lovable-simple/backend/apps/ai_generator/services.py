import requests
import json
from typing import Dict
from django.conf import settings

class OllamaService:
    def __init__(self):
        self.host = settings.OLLAMA_HOST
        self.model = settings.OLLAMA_MODEL
        self.base_url = f"http://{self.host}/api"
    
    def generate_website(self, prompt: str) -> Dict:
        """Generate website from natural language prompt"""
        system_prompt = self._build_system_prompt()
        full_prompt = f"{system_prompt}\n\nUser Request: {prompt}\n\nGenerate a complete website:"
        
        try:
            response = requests.post(
                f"{self.base_url}/generate",
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=300
            )
            
            if response.status_code == 200:
                result = response.json()
                raw_response = result.get('response', '')
                print(f"Raw AI response: {raw_response[:500]}...")  # Debug output
                return self._parse_response(raw_response)
            else:
                return self._fallback_response(prompt)
                
        except Exception as e:
            print(f"Ollama error: {e}")
            return self._fallback_response(prompt)
    
    def _build_system_prompt(self) -> str:
        return """You are an expert web developer. Create complete, beautiful websites from user prompts.

Think through the requirements, then provide your final answer as a JSON object containing the website files.

After your thinking, end your response with a JSON object in this exact format:

{
    "files": [
        {
            "name": "index.html",
            "content": "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>Generated Website</title><link rel=\"stylesheet\" href=\"style.css\"></head><body><h1>Hello World</h1><script src=\"script.js\"></script></body></html>"
        },
        {
            "name": "style.css", 
            "content": "body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; } h1 { color: white; text-align: center; font-size: 3em; text-shadow: 2px 2px 4px rgba(0,0,0,0.3); }"
        },
        {
            "name": "script.js",
            "content": "document.addEventListener('DOMContentLoaded', function() { console.log('Beautiful website loaded!'); });"
        }
    ],
    "description": "A beautiful, modern website"
}

Guidelines:
- Create semantic HTML5 with proper structure
- Use modern CSS with gradients, shadows, and responsive design
- Add interactive JavaScript for enhanced user experience  
- Make it visually stunning and professional
- Ensure all code works standalone (no external dependencies)
- Use modern web design trends and best practices"""
    
    def _parse_response(self, response: str) -> Dict:
        """Parse AI response and extract files"""
        # DeepSeek R1 model includes thinking process, so we need to extract JSON carefully
        
        # First, try to find JSON in the response
        json_start = -1
        json_end = -1
        
        # Look for JSON object starting with {
        for i, char in enumerate(response):
            if char == '{':
                json_start = i
                break
        
        if json_start != -1:
            # Find the matching closing brace
            brace_count = 0
            for i in range(json_start, len(response)):
                if response[i] == '{':
                    brace_count += 1
                elif response[i] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        json_end = i + 1
                        break
        
        if json_start != -1 and json_end != -1:
            json_text = response[json_start:json_end]
            try:
                data = json.loads(json_text)
                
                # Handle DeepSeek R1 format with html_content
                if 'html_content' in data:
                    return {
                        "files": [
                            {
                                "name": "index.html",
                                "content": data['html_content']
                            },
                            {
                                "name": "style.css",
                                "content": "body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; } h1 { color: white; text-align: center; font-size: 3em; text-shadow: 2px 2px 4px rgba(0,0,0,0.3); }"
                            },
                            {
                                "name": "script.js",
                                "content": "document.addEventListener('DOMContentLoaded', function() { console.log('Beautiful website loaded!'); });"
                            }
                        ],
                        "description": "Generated website from DeepSeek R1"
                    }
                
                # Standard format with files array
                if 'files' in data and isinstance(data['files'], list):
                    return data
                    
            except json.JSONDecodeError:
                pass
        
        # Try to parse the entire response as JSON
        try:
            data = json.loads(response.strip())
            if 'files' in data:
                return data
        except json.JSONDecodeError:
            pass
        
        # Fallback: extract HTML/CSS/JS from text response
        return self._extract_code_from_text(response)
    
    def _extract_code_from_text(self, text: str) -> Dict:
        """Extract code blocks from text response"""
        files = []
        
        # Look for HTML
        if '<!DOCTYPE html>' in text or '<html' in text:
            html_start = text.find('<!DOCTYPE html>')
            if html_start == -1:
                html_start = text.find('<html')
            html_end = text.find('</html>') + 7
            if html_start != -1 and html_end > html_start:
                html_content = text[html_start:html_end]
                files.append({
                    "name": "index.html",
                    "content": html_content
                })
        
        # Look for CSS
        if 'body {' in text or '.container {' in text:
            # Simple CSS extraction
            css_content = "body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }"
            files.append({
                "name": "style.css", 
                "content": css_content
            })
        
        # Add basic JS
        files.append({
            "name": "script.js",
            "content": "console.log('Website loaded successfully!');"
        })
        
        return {
            "files": files,
            "description": "Generated website"
        }
    
    def _fallback_response(self, prompt: str) -> Dict:
        """Fallback when AI generation fails"""
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Generated Website</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>Welcome!</h1>
        </header>
        <main>
            <p>This website was generated from your prompt: "{prompt}"</p>
            <p>Here's your content!</p>
        </main>
    </div>
    <script src="script.js"></script>
</body>
</html>"""
        
        css_content = """
body {
    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    margin: 0;
    padding: 0;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
}

.container {
    max-width: 800px;
    margin: 0 auto;
    padding: 40px 20px;
    background: white;
    min-height: calc(100vh - 80px);
    box-shadow: 0 0 20px rgba(0,0,0,0.1);
}

header h1 {
    color: #333;
    text-align: center;
    margin-bottom: 30px;
    font-size: 2.5em;
}

main p {
    color: #666;
    line-height: 1.6;
    font-size: 1.1em;
    margin-bottom: 20px;
}
"""
        
        js_content = """
document.addEventListener('DOMContentLoaded', function() {
    console.log('Website generated successfully!');
    
    // Add some interactive elements
    const header = document.querySelector('h1');
    if (header) {
        header.addEventListener('click', function() {
            header.style.color = header.style.color === 'blue' ? '#333' : 'blue';
        });
    }
});
"""
        
        return {
            "files": [
                {"name": "index.html", "content": html_content},
                {"name": "style.css", "content": css_content},
                {"name": "script.js", "content": js_content}
            ],
            "description": f"Website generated from prompt: {prompt}"
        } 