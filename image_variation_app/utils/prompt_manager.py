import os
import json
from datetime import datetime
from typing import List, Dict, Optional

class PromptManager:
    """Enhanced prompt management with categories, favorites, and custom prompts."""
    
    def __init__(self, prompts_file="prompts.txt", config_file="prompt_config.json"):
        self.prompts_file = prompts_file
        self.config_file = config_file
        self.prompts = []
        self.config = {
            'favorites': [],
            'custom_prompts': [],
            'usage_stats': {},
            'categories': {},
            'last_updated': None
        }
        
        self.load_config()
        self.load_prompts()
    
    def load_config(self):
        """Load prompt configuration from file."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    self.config.update(loaded_config)
            except Exception as e:
                print(f"Error loading config: {e}")
    
    def save_config(self):
        """Save prompt configuration to file."""
        try:
            self.config['last_updated'] = datetime.now().isoformat()
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def load_prompts(self):
        """Load prompts from file."""
        if os.path.exists(self.prompts_file):
            try:
                with open(self.prompts_file, 'r', encoding='utf-8') as f:
                    self.prompts = [line.strip() for line in f if line.strip()]
            except Exception as e:
                print(f"Error loading prompts: {e}")
                self.prompts = self.get_default_prompts()
        else:
            self.prompts = self.get_default_prompts()
            self.save_prompts()
    
    def get_default_prompts(self):
        """Return enhanced default prompts with more variety."""
        return [
            # Artistic Styles
            "Transform into a watercolor painting style with soft, flowing brushstrokes",
            "Render in the style of Van Gogh's swirling, expressive brushwork",
            "Apply surreal, Salvador Dali-inspired melting and distortion effects",
            "Convert to a pop art style like Andy Warhol with bright, contrasting colors",
            "Create an abstract, expressionist interpretation with bold geometric shapes",
            "Transform into a classical Renaissance painting with rich, detailed textures",
            "Apply impressionist style with loose brushstrokes and light effects",
            "Render as a detailed oil painting with realistic textures and lighting",
            
            # Time Periods & Vintage
            "Convert to a vintage 1950s photograph with sepia tones and grain",
            "Transform into a medieval illuminated manuscript with gold leaf details",
            "Apply retro 80s synthwave aesthetics with neon colors and geometric patterns",
            "Create a Victorian-era daguerreotype with antique photographic effects",
            "Transform into 1920s art deco style with geometric patterns and metallic accents",
            
            # Fantasy & Sci-Fi
            "Apply a cyberpunk aesthetic with neon colors and digital glitch effects",
            "Apply a fantasy art style with magical elements and ethereal lighting",
            "Create a steampunk version with brass gears, copper pipes, and steam",
            "Transform into a space-age futuristic scene with holographic elements",
            "Apply apocalyptic wasteland aesthetics with rust and decay",
            
            # Mood & Atmosphere
            "Apply dramatic film noir lighting with deep shadows and high contrast",
            "Render with vibrant, tropical colors and lush, exotic atmosphere",
            "Apply a horror movie aesthetic with dark, ominous atmosphere",
            "Create a peaceful, zen garden atmosphere with soft, calming tones",
            "Apply dramatic sunset lighting with warm, golden hour colors",
            
            # Art Mediums
            "Render as a detailed pencil sketch with realistic shading and texture",
            "Convert to a children's book illustration with whimsical, colorful style",
            "Render with a modern street art/graffiti style with bold colors",
            "Transform into a charcoal drawing with deep blacks and subtle grays",
            "Create as a vintage comic book illustration with halftone dots",
            
            # Modern & Minimalist
            "Create a minimalist, geometric interpretation with clean lines",
            "Apply Scandinavian design aesthetics with clean, functional beauty",
            "Transform into a modern architectural visualization style",
            
            # Cultural & Regional
            "Transform into a Japanese anime/manga style with expressive features",
            "Apply traditional Chinese ink painting style with flowing brushwork",
            "Create in the style of Mexican Day of the Dead folk art",
            "Transform into Aboriginal dot painting style with symbolic patterns"
        ]
    
    def save_prompts(self):
        """Save current prompts to file."""
        try:
            with open(self.prompts_file, 'w', encoding='utf-8') as f:
                for prompt in self.prompts:
                    f.write(f"{prompt}\n")
        except Exception as e:
            print(f"Error saving prompts: {e}")
    
    def get_all_prompts(self):
        """Get all available prompts including custom ones."""
        all_prompts = self.prompts.copy()
        all_prompts.extend(self.config['custom_prompts'])
        return all_prompts
    
    def get_prompts_by_category(self):
        """Organize prompts by enhanced categories."""
        categories = {
            "Artistic Styles": [
                "Transform into a watercolor painting style with soft, flowing brushstrokes",
                "Render in the style of Van Gogh's swirling, expressive brushwork",
                "Apply surreal, Salvador Dali-inspired melting and distortion effects",
                "Convert to a pop art style like Andy Warhol with bright, contrasting colors",
                "Create an abstract, expressionist interpretation with bold geometric shapes",
                "Transform into a classical Renaissance painting with rich, detailed textures",
                "Apply impressionist style with loose brushstrokes and light effects",
                "Render as a detailed oil painting with realistic textures and lighting"
            ],
            "Time Periods & Vintage": [
                "Convert to a vintage 1950s photograph with sepia tones and grain",
                "Transform into a medieval illuminated manuscript with gold leaf details",
                "Apply retro 80s synthwave aesthetics with neon colors and geometric patterns",
                "Create a Victorian-era daguerreotype with antique photographic effects",
                "Transform into 1920s art deco style with geometric patterns and metallic accents"
            ],
            "Fantasy & Sci-Fi": [
                "Apply a cyberpunk aesthetic with neon colors and digital glitch effects",
                "Apply a fantasy art style with magical elements and ethereal lighting",
                "Create a steampunk version with brass gears, copper pipes, and steam",
                "Transform into a space-age futuristic scene with holographic elements",
                "Apply apocalyptic wasteland aesthetics with rust and decay"
            ],
            "Mood & Atmosphere": [
                "Apply dramatic film noir lighting with deep shadows and high contrast",
                "Render with vibrant, tropical colors and lush, exotic atmosphere",
                "Apply a horror movie aesthetic with dark, ominous atmosphere",
                "Create a peaceful, zen garden atmosphere with soft, calming tones",
                "Apply dramatic sunset lighting with warm, golden hour colors"
            ],
            "Art Mediums": [
                "Render as a detailed pencil sketch with realistic shading and texture",
                "Convert to a children's book illustration with whimsical, colorful style",
                "Render with a modern street art/graffiti style with bold colors",
                "Transform into a charcoal drawing with deep blacks and subtle grays",
                "Create as a vintage comic book illustration with halftone dots"
            ],
            "Modern & Minimalist": [
                "Create a minimalist, geometric interpretation with clean lines",
                "Apply Scandinavian design aesthetics with clean, functional beauty",
                "Transform into a modern architectural visualization style"
            ],
            "Cultural & Regional": [
                "Transform into a Japanese anime/manga style with expressive features",
                "Apply traditional Chinese ink painting style with flowing brushwork",
                "Create in the style of Mexican Day of the Dead folk art",
                "Transform into Aboriginal dot painting style with symbolic patterns"
            ]
        }
        
        # Add custom prompts category if any exist
        if self.config['custom_prompts']:
            categories["Custom Prompts"] = self.config['custom_prompts']
        
        # Add favorites category if any exist
        if self.config['favorites']:
            categories["Favorites"] = self.config['favorites']
        
        return categories
    
    def add_prompt(self, prompt: str, is_custom: bool = True):
        """Add a new prompt."""
        if not prompt or prompt in self.get_all_prompts():
            return False
        
        if is_custom:
            self.config['custom_prompts'].append(prompt)
            self.save_config()
        else:
            self.prompts.append(prompt)
            self.save_prompts()
        
        return True
    
    def remove_prompt(self, prompt: str):
        """Remove a prompt."""
        removed = False
        
        if prompt in self.prompts:
            self.prompts.remove(prompt)
            self.save_prompts()
            removed = True
        
        if prompt in self.config['custom_prompts']:
            self.config['custom_prompts'].remove(prompt)
            removed = True
        
        if prompt in self.config['favorites']:
            self.config['favorites'].remove(prompt)
            removed = True
        
        if removed:
            self.save_config()
        
        return removed
    
    def add_to_favorites(self, prompt: str):
        """Add prompt to favorites."""
        if prompt in self.get_all_prompts() and prompt not in self.config['favorites']:
            self.config['favorites'].append(prompt)
            self.save_config()
            return True
        return False
    
    def remove_from_favorites(self, prompt: str):
        """Remove prompt from favorites."""
        if prompt in self.config['favorites']:
            self.config['favorites'].remove(prompt)
            self.save_config()
            return True
        return False
    
    def record_usage(self, prompt: str):
        """Record prompt usage for statistics."""
        if prompt not in self.config['usage_stats']:
            self.config['usage_stats'][prompt] = {
                'count': 0,
                'first_used': datetime.now().isoformat(),
                'last_used': None
            }
        
        self.config['usage_stats'][prompt]['count'] += 1
        self.config['usage_stats'][prompt]['last_used'] = datetime.now().isoformat()
        self.save_config()
    
    def get_popular_prompts(self, limit: int = 10):
        """Get most popular prompts by usage."""
        sorted_prompts = sorted(
            self.config['usage_stats'].items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )
        return [prompt for prompt, stats in sorted_prompts[:limit]]
    
    def get_random_prompts(self, count: int = 5, category: Optional[str] = None):
        """Get random selection of prompts, optionally from a specific category."""
        import random
        
        if category:
            categories = self.get_prompts_by_category()
            if category in categories:
                available_prompts = categories[category]
            else:
                available_prompts = self.get_all_prompts()
        else:
            available_prompts = self.get_all_prompts()
        
        return random.sample(available_prompts, min(count, len(available_prompts)))
    
    def search_prompts(self, query: str):
        """Search prompts by keyword."""
        query = query.lower()
        all_prompts = self.get_all_prompts()
        return [prompt for prompt in all_prompts if query in prompt.lower()]
    
    def get_prompt_suggestions(self, base_prompt: str, count: int = 3):
        """Get suggested prompts based on a base prompt."""
        # Simple keyword-based suggestions
        keywords = base_prompt.lower().split()
        suggestions = []
        
        for prompt in self.get_all_prompts():
            if prompt != base_prompt:
                prompt_words = prompt.lower().split()
                common_words = set(keywords) & set(prompt_words)
                if common_words:
                    suggestions.append((prompt, len(common_words)))
        
        # Sort by relevance and return top suggestions
        suggestions.sort(key=lambda x: x[1], reverse=True)
        return [prompt for prompt, score in suggestions[:count]]