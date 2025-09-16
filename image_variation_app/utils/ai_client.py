import google.generativeai as genai
import os
from PIL import Image
import requests
import base64
import io
import time

class GeminiAIClient:
    """Client for interacting with Google's Gemini AI API."""
    
    def __init__(self, api_key):
        self.api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
            # Updated model name for current API version
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.model = None
            print("Warning: No Gemini API key provided")
    
    def is_configured(self):
        """Check if the client is properly configured."""
        return self.model is not None and self.api_key is not None
    
    def generate_image_variation(self, image_path, prompt, max_retries=3):
        """Generate a variation of the given image using the provided prompt."""
        if not self.is_configured():
            return {"error": "Gemini API not configured"}
        
        try:
            # Load and prepare the image
            with Image.open(image_path) as img:
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # Create the full prompt for image variation
                full_prompt = f"""
                Please analyze this image and create a detailed creative description based on this direction: {prompt}
                
                Describe how the image would look if transformed according to this creative prompt.
                Keep the core composition and subject matter recognizable while applying the creative transformation.
                Provide a vivid, detailed description that captures the essence of the transformation.
                """
                
                # Use the updated API call for vision models
                response = self.model.generate_content([full_prompt, img])
                
                return {
                    "success": True,
                    "description": response.text,
                    "prompt_used": prompt,
                    "note": "This version generates descriptions. Image generation requires additional services."
                }
                
        except Exception as e:
            return {
                "error": f"Failed to generate variation: {str(e)}",
                "prompt_used": prompt
            }
    
    def generate_multiple_variations(self, image_path, prompts, delay_between_calls=1):
        """Generate multiple variations using different prompts."""
        if not self.is_configured():
            return [{"error": "Gemini API not configured"}] * len(prompts)
        
        results = []
        
        for i, prompt in enumerate(prompts):
            print(f"Generating variation {i+1}/{len(prompts)}: {prompt[:50]}...")
            
            result = self.generate_image_variation(image_path, prompt)
            results.append(result)
            
            # Add delay to respect rate limits
            if i < len(prompts) - 1:
                time.sleep(delay_between_calls)
        
        return results
    
    def test_connection(self):
        """Test the API connection."""
        if not self.is_configured():
            return False, "API not configured"
        
        try:
            # List available models to verify API access
            models = genai.list_models()
            available_models = [m.name for m in models if 'generateContent' in m.supported_generation_methods]
            
            if available_models:
                return True, f"Connection successful. Available models: {', '.join(available_models[:3])}..."
            else:
                return False, "No supported models found"
            
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def list_available_models(self):
        """List all available models."""
        if not self.is_configured():
            return []
        
        try:
            models = genai.list_models()
            return [(m.name, m.supported_generation_methods) for m in models]
        except Exception as e:
            print(f"Error listing models: {e}")
            return []