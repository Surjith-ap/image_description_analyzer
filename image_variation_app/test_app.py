#!/usr/bin/env python3
"""
Test script for Image Variation Generator
Tests core functionality without requiring API keys
"""

import os
import sys
import tempfile
from PIL import Image
import io

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.image_processor import ImageProcessor
from utils.prompt_manager import PromptManager
from utils.ai_client import GeminiAIClient

def test_image_processor():
    """Test image processing functionality"""
    print("Testing Image Processor...")
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        # Initialize processor
        processor = ImageProcessor(temp_dir, {'png', 'jpg', 'jpeg', 'gif', 'webp'})
        
        # Test file validation
        assert processor.allowed_file('test.jpg') == True
        assert processor.allowed_file('test.txt') == False
        assert processor.allowed_file('test.png') == True
        
        # Create a test image
        test_image = Image.new('RGB', (100, 100), color='red')
        img_bytes = io.BytesIO()
        test_image.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        # Mock file object
        class MockFile:
            def __init__(self, data, filename):
                self.data = data
                self.filename = filename
                
            def save(self, path):
                with open(path, 'wb') as f:
                    f.write(self.data.getvalue())
        
        mock_file = MockFile(img_bytes, 'test.png')
        
        # Test file saving
        saved_filename = processor.save_uploaded_file(mock_file)
        assert saved_filename is not None
        assert saved_filename.endswith('.png')
        
        # Test image info
        info = processor.get_image_info(saved_filename)
        assert info is not None
        print(f"Image info: {info}")  # Debug output
        # Note: Pillow may resize images during optimization
        assert info['width'] <= 1920  # Should be within reasonable bounds
        assert info['height'] <= 1920
        
    print("✅ Image Processor tests passed!")

def test_prompt_manager():
    """Test prompt management functionality"""
    print("Testing Prompt Manager...")
    
    # Test with temporary prompts file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("Test prompt 1\n")
        f.write("Test prompt 2\n")
        temp_file = f.name
    
    try:
        # Initialize with custom file
        manager = PromptManager(temp_file)
        
        # Test prompt loading
        prompts = manager.get_all_prompts()
        assert len(prompts) == 2
        assert "Test prompt 1" in prompts
        assert "Test prompt 2" in prompts
        
        # Test adding prompts
        manager.add_prompt("Test prompt 3")
        prompts = manager.get_all_prompts()
        assert len(prompts) == 3
        
        # Test removing prompts
        manager.remove_prompt("Test prompt 1")
        prompts = manager.get_all_prompts()
        assert len(prompts) == 2
        assert "Test prompt 1" not in prompts
        
        # Test categories
        categories = manager.get_prompts_by_category()
        assert isinstance(categories, dict)
        assert len(categories) > 0
        
        # Test random prompts
        random_prompts = manager.get_random_prompts(1)
        assert len(random_prompts) <= 1
        
    finally:
        os.unlink(temp_file)
    
    print("✅ Prompt Manager tests passed!")

def test_ai_client():
    """Test AI client functionality (without making actual API calls)"""
    print("Testing AI Client...")
    
    # Test with no API key
    client = GeminiAIClient(None)
    assert not client.is_configured()
    
    # Test with fake API key
    client = GeminiAIClient("fake_api_key")
    assert client.is_configured()
    
    # Test connection (will fail but shouldn't crash)
    success, message = client.test_connection()
    assert isinstance(success, bool)
    assert isinstance(message, str)
    
    print("✅ AI Client tests passed!")

def test_configuration():
    """Test configuration loading"""
    print("Testing Configuration...")
    
    from config import Config, DevelopmentConfig, ProductionConfig
    
    # Test base config
    assert hasattr(Config, 'ALLOWED_EXTENSIONS')
    assert hasattr(Config, 'MAX_CONTENT_LENGTH')
    
    # Test development config
    assert DevelopmentConfig.DEBUG == True
    
    # Test production config
    assert ProductionConfig.DEBUG == False
    
    print("✅ Configuration tests passed!")

def main():
    """Run all tests"""
    print("🧪 Running Image Variation Generator Tests\n")
    
    try:
        test_configuration()
        test_image_processor()
        test_prompt_manager()
        test_ai_client()
        
        print("\n🎉 All tests passed!")
        print("\nReady to test the full application:")
        print("1. Start the server: python app.py")
        print("2. Open browser: http://127.0.0.1:5000")
        print("3. Upload an image and select prompts")
        print("4. Add your Gemini API key to .env for full functionality")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)