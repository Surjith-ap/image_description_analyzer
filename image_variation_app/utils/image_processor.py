import os
from PIL import Image, ImageOps, ExifTags
from werkzeug.utils import secure_filename
import uuid
import hashlib
import json
from datetime import datetime, timedelta

class ImageProcessor:
    """Enhanced image processing operations with advanced features."""
    
    def __init__(self, upload_folder, allowed_extensions):
        self.upload_folder = upload_folder
        self.allowed_extensions = allowed_extensions
        self.max_dimension = 2048  # Maximum width or height
        self.quality = 85  # JPEG quality
        
    def allowed_file(self, filename):
        """Check if file extension is allowed."""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def get_file_hash(self, file_data):
        """Generate MD5 hash of file content to detect duplicates."""
        return hashlib.md5(file_data).hexdigest()
    
    def save_uploaded_file(self, file):
        """Save uploaded file securely with enhanced processing."""
        if not file or not self.allowed_file(file.filename):
            return None, "Invalid file type"
        
        try:
            # Read file data
            file_data = file.read()
            file.seek(0)  # Reset file pointer
            
            # Check for duplicates
            file_hash = self.get_file_hash(file_data)
            existing_file = self._check_duplicate(file_hash)
            if existing_file:
                return existing_file, "File already exists"
            
            # Generate unique filename
            file_ext = file.filename.rsplit('.', 1)[1].lower()
            filename = f"{uuid.uuid4()}.{file_ext}"
            
            # Ensure upload directory exists
            os.makedirs(self.upload_folder, exist_ok=True)
            
            filepath = os.path.join(self.upload_folder, filename)
            
            # Save and process image
            with open(filepath, 'wb') as f:
                f.write(file_data)
            
            # Process and optimize image
            processed_info = self._process_image(filepath)
            
            # Save metadata
            self._save_metadata(filename, file_hash, processed_info)
            
            return filename, "Success"
            
        except Exception as e:
            return None, f"Upload failed: {str(e)}"
    
    def _check_duplicate(self, file_hash):
        """Check if file with same hash already exists."""
        metadata_file = os.path.join(self.upload_folder, 'metadata.json')
        if not os.path.exists(metadata_file):
            return None
            
        try:
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
            
            for filename, info in metadata.items():
                if info.get('hash') == file_hash:
                    # Check if file still exists
                    if os.path.exists(os.path.join(self.upload_folder, filename)):
                        return filename
            return None
        except:
            return None
    
    def _save_metadata(self, filename, file_hash, image_info):
        """Save file metadata for tracking."""
        metadata_file = os.path.join(self.upload_folder, 'metadata.json')
        
        # Load existing metadata
        metadata = {}
        if os.path.exists(metadata_file):
            try:
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
            except:
                metadata = {}
        
        # Add new metadata
        metadata[filename] = {
            'hash': file_hash,
            'upload_time': datetime.now().isoformat(),
            'original_info': image_info,
            'processed': True
        }
        
        # Save metadata
        try:
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
        except Exception as e:
            print(f"Failed to save metadata: {e}")
    
    def _process_image(self, filepath):
        """Enhanced image processing with EXIF handling."""
        try:
            with Image.open(filepath) as img:
                original_info = {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode
                }
                
                # Handle EXIF orientation
                img = self._fix_orientation(img)
                
                # Convert to RGB if necessary
                if img.mode in ('RGBA', 'P'):
                    # Create white background for transparency
                    if img.mode == 'RGBA':
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        background.paste(img, mask=img.split()[-1])  # Use alpha channel as mask
                        img = background
                    else:
                        img = img.convert('RGB')
                
                # Resize if too large
                if img.width > self.max_dimension or img.height > self.max_dimension:
                    img = ImageOps.contain(img, (self.max_dimension, self.max_dimension), Image.Resampling.LANCZOS)
                
                # Save optimized version
                if filepath.lower().endswith(('.jpg', '.jpeg')):
                    img.save(filepath, 'JPEG', optimize=True, quality=self.quality)
                else:
                    img.save(filepath, optimize=True, quality=self.quality)
                
                return {
                    'original': original_info,
                    'processed': {
                        'width': img.width,
                        'height': img.height,
                        'format': 'JPEG' if filepath.lower().endswith(('.jpg', '.jpeg')) else img.format,
                        'mode': img.mode
                    }
                }
                
        except Exception as e:
            print(f"Error processing image: {e}")
            return None
    
    def _fix_orientation(self, img):
        """Fix image orientation based on EXIF data."""
        try:
            if hasattr(img, '_getexif'):
                exif = img._getexif()
                if exif is not None:
                    for tag, value in exif.items():
                        if tag in ExifTags.TAGS and ExifTags.TAGS[tag] == 'Orientation':
                            if value == 3:
                                img = img.rotate(180, expand=True)
                            elif value == 6:
                                img = img.rotate(270, expand=True)
                            elif value == 8:
                                img = img.rotate(90, expand=True)
                            break
        except:
            pass  # EXIF processing failed, continue without rotation
        return img
    
    def get_image_info(self, filename):
        """Get basic image information."""
        filepath = os.path.join(self.upload_folder, filename)
        try:
            with Image.open(filepath) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'size_mb': round(os.path.getsize(filepath) / (1024 * 1024), 2)
                }
        except Exception as e:
            print(f"Error getting image info: {e}")
            return None
    
    def cleanup_old_files(self, max_age_hours=24):
        """Remove old uploaded files."""
        import time
        current_time = time.time()
        
        try:
            for filename in os.listdir(self.upload_folder):
                filepath = os.path.join(self.upload_folder, filename)
                if os.path.isfile(filepath):
                    file_age = current_time - os.path.getctime(filepath)
                    if file_age > (max_age_hours * 3600):
                        os.remove(filepath)
                        print(f"Cleaned up old file: {filename}")
        except Exception as e:
            print(f"Error during cleanup: {e}")