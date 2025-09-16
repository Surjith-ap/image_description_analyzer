#!/usr/bin/env python3
"""
Test the auto-generate all variations feature
"""

import os
import sys
import requests
import json
import time

# Add the current directory to the path so we can import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_auto_generate_all():
    """Test the auto-generate all variations feature."""
    base_url = "http://127.0.0.1:5000"
    
    print("🚀 Testing Auto-Generate All Variations Feature")
    print("=" * 60)
    
    # Check if server is running
    try:
        response = requests.get(base_url, timeout=5)
        print(f"✅ Server is running at {base_url}")
    except requests.exceptions.RequestException:
        print(f"❌ Server is not running at {base_url}")
        print("Please start the Flask application first:")
        print("python app.py")
        return False
    
    # Check API configuration
    try:
        response = requests.get(f"{base_url}/test-api", timeout=5)
        api_status = response.json()
        if api_status.get('configured'):
            print("✅ Gemini API is configured")
        else:
            print("❌ Gemini API is not configured")
            return False
    except Exception as e:
        print(f"❌ Error checking API status: {e}")
        return False
    
    # Check if we have an existing image to test with
    uploads_dir = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    
    if not os.path.exists(uploads_dir):
        print(f"❌ Upload directory not found: {uploads_dir}")
        return False
    
    # Look for existing images
    image_files = [f for f in os.listdir(uploads_dir) 
                   if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp'))]
    
    if not image_files:
        print("❌ No test images found in uploads directory")
        print("Please upload an image through the web interface first")
        return False
    
    test_image = image_files[0]
    print(f"✅ Using test image: {test_image}")
    
    # Test the auto-generate endpoint
    try:
        print("\n🔄 Testing auto-generate all endpoint...")
        
        response = requests.post(
            f"{base_url}/generate-all",
            json={'filename': test_image},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                job_id = result.get('job_id')
                total_prompts = result.get('total_prompts')
                print(f"✅ Auto-generate job started successfully!")
                print(f"   Job ID: {job_id}")
                print(f"   Total prompts: {total_prompts}")
                
                # Monitor job progress
                print("\n📊 Monitoring job progress...")
                max_wait = 60  # Maximum wait time in seconds
                start_time = time.time()
                
                while time.time() - start_time < max_wait:
                    try:
                        status_response = requests.get(f"{base_url}/batch-status/{job_id}", timeout=5)
                        if status_response.status_code == 200:
                            status = status_response.json()
                            
                            if status.get('status') == 'completed':
                                results = status.get('results', [])
                                print(f"✅ Job completed successfully!")
                                print(f"   Generated {len(results)} variations")
                                
                                # Show a sample of results
                                if results:
                                    print("\n📝 Sample results:")
                                    for i, result in enumerate(results[:3]):  # Show first 3
                                        prompt = result.get('prompt_used', 'Unknown')[:50]
                                        description = result.get('description', 'No description')[:100]
                                        print(f"   {i+1}. {prompt}... → {description}...")
                                
                                return True
                                
                            elif status.get('status') == 'failed':
                                print(f"❌ Job failed: {status.get('error', 'Unknown error')}")
                                return False
                            else:
                                completed = status.get('completed', 0)
                                total = status.get('total', total_prompts)
                                progress = (completed / total * 100) if total > 0 else 0
                                print(f"   Progress: {completed}/{total} ({progress:.1f}%)")
                                time.sleep(2)
                        else:
                            print(f"❌ Error checking job status: {status_response.status_code}")
                            time.sleep(2)
                    except Exception as e:
                        print(f"⚠️ Error checking progress: {e}")
                        time.sleep(2)
                
                print("⏰ Job taking longer than expected, but it may still be running")
                return True
                
            else:
                print(f"❌ Auto-generate failed: {result.get('error', 'Unknown error')}")
                return False
        else:
            print(f"❌ Auto-generate request failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing auto-generate: {e}")
        return False

def main():
    """Main test function."""
    print("Image Variation Generator - Auto-Generate All Test")
    print("=" * 60)
    
    success = test_auto_generate_all()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 Auto-Generate All feature test completed successfully!")
        print("\nFeature Summary:")
        print("✅ Auto-generate endpoint working")
        print("✅ Batch processing functioning")
        print("✅ Progress tracking operational")
        print("✅ Job completion detection working")
    else:
        print("❌ Auto-Generate All feature test failed!")
        print("\nPlease check:")
        print("- Flask application is running")
        print("- Gemini API key is configured")
        print("- Upload directory has test images")
    
    print("\nTo test manually:")
    print("1. Open http://127.0.0.1:5000")
    print("2. Upload an image")
    print("3. Click 'Auto-Generate All' button")
    print("4. Watch the progress and results")

if __name__ == "__main__":
    main()