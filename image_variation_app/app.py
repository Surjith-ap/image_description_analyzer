from flask import Flask, render_template, request, jsonify, send_from_directory, flash, redirect, url_for
import os
import asyncio
import threading
import time
from config import config
from utils.image_processor import ImageProcessor
from utils.ai_client import GeminiAIClient
from utils.prompt_manager import PromptManager
from utils.batch_processor import BatchProcessor

def create_app(config_name='development'):
    """Application factory pattern with enhanced functionality."""
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize components
    image_processor = ImageProcessor(
        app.config['UPLOAD_FOLDER'], 
        app.config['ALLOWED_EXTENSIONS']
    )
    
    ai_client = GeminiAIClient(app.config['GEMINI_API_KEY'])
    prompt_manager = PromptManager()
    
    # Initialize batch processor
    batch_processor = BatchProcessor(ai_client, max_concurrent_jobs=2)
    
    # Store active event loop for async operations
    app.event_loop = None
    app.loop_thread = None
    
    @app.route('/')
    def index():
        """Main upload page."""
        prompts_by_category = prompt_manager.get_prompts_by_category()
        return render_template('index.html', prompts_by_category=prompts_by_category)
    
    @app.route('/upload', methods=['POST'])
    def upload_file():
        """Enhanced file upload with better error handling."""
        if 'file' not in request.files:
            return jsonify({'error': 'No file selected'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file:
            filename, message = image_processor.save_uploaded_file(file)
            if filename:
                image_info = image_processor.get_image_info(filename)
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'message': message,
                    'image_info': image_info
                })
            else:
                return jsonify({'error': message}), 400
        
        return jsonify({'error': 'Upload failed'}), 500
    
    @app.route('/generate', methods=['POST'])
    def generate_variations():
        """Generate image variations using batch processing with auto-generate all feature."""
        data = request.get_json()
        
        if not data or 'filename' not in data:
            return jsonify({'error': 'Missing required data'}), 400
        
        filename = data['filename']
        selected_prompts = data.get('prompts', [])
        auto_generate_all = data.get('auto_generate_all', False)
        use_batch = data.get('use_batch', len(selected_prompts) > 3)
        
        # If no prompts selected, use auto-generate all mode
        if not selected_prompts or auto_generate_all:
            selected_prompts = prompt_manager.get_all_prompts()
            auto_generate_all = True
            use_batch = True  # Always use batch for auto-generate all
            
            return jsonify({
                'info': 'Auto-generate mode activated - using all available prompts',
                'prompt_count': len(selected_prompts),
                'auto_mode': True,
                'proceeding_with_batch': True
            })
        
        if not selected_prompts:
            return jsonify({'error': 'No prompts available'}), 400
        
        # Check if API is configured
        if not ai_client.is_configured():
            return jsonify({'error': 'AI service not configured. Please add your Gemini API key.'}), 500
        
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(image_path):
            return jsonify({'error': 'Image file not found'}), 404
        
        # Record prompt usage
        for prompt in selected_prompts:
            prompt_manager.record_usage(prompt)
        
        if use_batch:
            # Use batch processing for multiple prompts
            job_id = batch_processor.create_job(image_path, selected_prompts)
            
            # Start the job asynchronously
            def start_async_job():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                def progress_callback(current, total, result):
                    # You can add real-time progress updates here if needed
                    print(f"Progress: {current}/{total} - {result.get('prompt', 'Unknown')}")
                
                batch_processor.start_job(job_id, progress_callback)
                loop.run_until_complete(asyncio.sleep(0.1))  # Keep loop alive briefly
            
            if not app.loop_thread or not app.loop_thread.is_alive():
                app.loop_thread = threading.Thread(target=start_async_job, daemon=True)
                app.loop_thread.start()
            
            return jsonify({
                'success': True,
                'job_id': job_id,
                'batch_mode': True,
                'auto_generate_all': auto_generate_all,
                'total_prompts': len(selected_prompts),
                'message': f'{"Auto-generating all variations" if auto_generate_all else "Batch processing"} started'
            })
        else:
            # Use direct processing for few prompts
            results = ai_client.generate_multiple_variations(image_path, selected_prompts)
            
            return jsonify({
                'success': True,
                'results': results,
                'original_filename': filename,
                'batch_mode': False,
                'auto_generate_all': auto_generate_all
            })
    
    @app.route('/prompts')
    def get_prompts():
        """Get all available prompts with enhanced data."""
        return jsonify({
            'prompts': prompt_manager.get_all_prompts(),
            'categories': prompt_manager.get_prompts_by_category(),
            'favorites': prompt_manager.config['favorites'],
            'popular': prompt_manager.get_popular_prompts(10)
        })
    
    @app.route('/prompts/add', methods=['POST'])
    def add_custom_prompt():
        """Add a custom prompt."""
        data = request.get_json()
        prompt = data.get('prompt', '').strip()
        
        if not prompt:
            return jsonify({'error': 'Prompt cannot be empty'}), 400
        
        if prompt_manager.add_prompt(prompt, is_custom=True):
            return jsonify({
                'success': True,
                'message': 'Custom prompt added successfully'
            })
        else:
            return jsonify({'error': 'Prompt already exists'}), 400
    
    @app.route('/prompts/favorite', methods=['POST'])
    def toggle_favorite():
        """Add or remove prompt from favorites."""
        data = request.get_json()
        prompt = data.get('prompt', '')
        action = data.get('action', 'add')  # 'add' or 'remove'
        
        if action == 'add':
            success = prompt_manager.add_to_favorites(prompt)
            message = 'Added to favorites' if success else 'Failed to add to favorites'
        else:
            success = prompt_manager.remove_from_favorites(prompt)
            message = 'Removed from favorites' if success else 'Failed to remove from favorites'
        
        return jsonify({
            'success': success,
            'message': message,
            'favorites': prompt_manager.config['favorites']
        })
    
    @app.route('/prompts/search')
    def search_prompts():
        """Search prompts by keyword."""
        query = request.args.get('q', '').strip()
        if not query:
            return jsonify({'prompts': []})
        
        results = prompt_manager.search_prompts(query)
        return jsonify({
            'prompts': results,
            'query': query,
            'count': len(results)
        })
    
    @app.route('/generate-interactive', methods=['POST'])
    def start_interactive_generation():
        """Start interactive one-by-one prompt generation."""
        data = request.get_json()
        
        if not data or 'filename' not in data:
            return jsonify({'error': 'Missing filename'}), 400
        
        filename = data['filename']
        
        # Check if API is configured
        if not ai_client.is_configured():
            return jsonify({'error': 'AI service not configured. Please add your Gemini API key.'}), 500
        
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(image_path):
            return jsonify({'error': 'Image file not found'}), 404
        
        # Get all available prompts
        all_prompts = prompt_manager.get_all_prompts()
        
        if not all_prompts:
            return jsonify({'error': 'No prompts available'}), 400
        
        # Create interactive session
        session_id = f"interactive_{filename}_{int(time.time())}"
        
        # Store session data (in a real app, use Redis or database)
        if not hasattr(app, 'interactive_sessions'):
            app.interactive_sessions = {}
        
        app.interactive_sessions[session_id] = {
            'filename': filename,
            'image_path': image_path,
            'prompts': all_prompts,
            'current_index': 0,
            'results': [],
            'created_at': time.time()
        }
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'total_prompts': len(all_prompts),
            'current_prompt': all_prompts[0],
            'prompt_number': 1,
            'message': 'Interactive generation started'
        })
    
    @app.route('/generate-next/<session_id>', methods=['POST'])
    def generate_next_prompt(session_id):
        """Generate with the current prompt in interactive session."""
        if not hasattr(app, 'interactive_sessions') or session_id not in app.interactive_sessions:
            return jsonify({'error': 'Invalid session ID'}), 404
        
        session = app.interactive_sessions[session_id]
        current_index = session['current_index']
        prompts = session['prompts']
        
        if current_index >= len(prompts):
            return jsonify({'error': 'All prompts completed'}), 400
        
        current_prompt = prompts[current_index]
        image_path = session['image_path']
        
        # Generate with current prompt
        try:
            result = ai_client.generate_image_description(image_path, current_prompt)
            
            # Record usage
            prompt_manager.record_usage(current_prompt)
            
            # Store result
            result_data = {
                'prompt_number': current_index + 1,
                'prompt_used': current_prompt,
                'description': result.get('description', ''),
                'success': result.get('success', False),
                'error': result.get('error', None),
                'timestamp': time.time()
            }
            
            session['results'].append(result_data)
            session['current_index'] = current_index + 1
            
            # Check if more prompts available
            has_next = session['current_index'] < len(prompts)
            next_prompt = prompts[session['current_index']] if has_next else None
            
            return jsonify({
                'success': True,
                'result': result_data,
                'has_next': has_next,
                'next_prompt': next_prompt,
                'next_prompt_number': session['current_index'] + 1 if has_next else None,
                'total_prompts': len(prompts),
                'completed_count': len(session['results'])
            })
            
        except Exception as e:
            return jsonify({'error': f'Generation failed: {str(e)}'}), 500
    
    @app.route('/interactive-status/<session_id>')
    def get_interactive_status(session_id):
        """Get status of interactive session."""
        if not hasattr(app, 'interactive_sessions') or session_id not in app.interactive_sessions:
            return jsonify({'error': 'Invalid session ID'}), 404
        
        session = app.interactive_sessions[session_id]
        current_index = session['current_index']
        prompts = session['prompts']
        
        has_next = current_index < len(prompts)
        current_prompt = prompts[current_index] if has_next else None
        
        return jsonify({
            'session_id': session_id,
            'total_prompts': len(prompts),
            'current_index': current_index,
            'current_prompt': current_prompt,
            'current_prompt_number': current_index + 1 if has_next else None,
            'has_next': has_next,
            'completed_count': len(session['results']),
            'results': session['results']
        })
    
    @app.route('/interactive-stop/<session_id>', methods=['POST'])
    def stop_interactive_generation(session_id):
        """Stop interactive generation and return all results."""
        if not hasattr(app, 'interactive_sessions') or session_id not in app.interactive_sessions:
            return jsonify({'error': 'Invalid session ID'}), 404
        
        session = app.interactive_sessions[session_id]
        results = session['results']
        
        # Clean up session
        del app.interactive_sessions[session_id]
        
        return jsonify({
            'success': True,
            'message': 'Interactive generation stopped',
            'total_results': len(results),
            'results': results
        })

    @app.route('/generate-all', methods=['POST'])
    def generate_all_variations():
        """Generate variations using all available prompts automatically."""
        data = request.get_json()
        
        if not data or 'filename' not in data:
            return jsonify({'error': 'Missing filename'}), 400
        
        filename = data['filename']
        
        # Check if API is configured
        if not ai_client.is_configured():
            return jsonify({'error': 'AI service not configured. Please add your Gemini API key.'}), 500
        
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        if not os.path.exists(image_path):
            return jsonify({'error': 'Image file not found'}), 404
        
        # Get all available prompts
        all_prompts = prompt_manager.get_all_prompts()
        
        if not all_prompts:
            return jsonify({'error': 'No prompts available'}), 400
        
        # Record usage for all prompts
        for prompt in all_prompts:
            prompt_manager.record_usage(prompt)
        
        # Create batch job for all prompts
        job_id = batch_processor.create_job(image_path, all_prompts)
        
        # Start the job asynchronously with progress tracking
        def start_async_job():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            def progress_callback(current, total, result):
                print(f"Auto-generating: {current}/{total} - {result.get('prompt', 'Unknown')[:50]}...")
            
            batch_processor.start_job(job_id, progress_callback)
            loop.run_until_complete(asyncio.sleep(0.1))
        
        if not app.loop_thread or not app.loop_thread.is_alive():
            app.loop_thread = threading.Thread(target=start_async_job, daemon=True)
            app.loop_thread.start()
        
        return jsonify({
            'success': True,
            'job_id': job_id,
            'mode': 'auto_generate_all',
            'total_prompts': len(all_prompts),
            'message': f'Auto-generating variations with {len(all_prompts)} prompts'
        })
    
    @app.route('/prompts/count')
    def get_prompts_count():
        """Get the total count of available prompts."""
        all_prompts = prompt_manager.get_all_prompts()
        categories = prompt_manager.get_prompts_by_category()
        
        return jsonify({
            'total_prompts': len(all_prompts),
            'categories_count': len(categories),
            'breakdown': {category: len(prompts) for category, prompts in categories.items()}
        })
    
    @app.route('/test-api')
    def test_api():
        """Test API connection."""
        success, message = ai_client.test_connection()
        available_models = ai_client.list_available_models() if ai_client.is_configured() else []
        
        return jsonify({
            'success': success,
            'message': message,
            'configured': ai_client.is_configured(),
            'available_models': available_models[:5]  # Show first 5 models
        })
    
    @app.route('/jobs/<job_id>/status')
    def get_job_status(job_id):
        """Get status of a batch processing job."""
        status = batch_processor.get_job_status(job_id)
        if status:
            return jsonify(status)
        else:
            return jsonify({'error': 'Job not found'}), 404
    
    @app.route('/jobs/<job_id>/results')
    def get_job_results(job_id):
        """Get results of a completed batch processing job."""
        results = batch_processor.get_job_results(job_id)
        if results is not None:
            return jsonify({
                'job_id': job_id,
                'results': results,
                'count': len(results)
            })
        else:
            return jsonify({'error': 'Job not found'}), 404
    
    @app.route('/jobs/<job_id>/cancel', methods=['POST'])
    def cancel_job(job_id):
        """Cancel a running batch processing job."""
        success = batch_processor.cancel_job(job_id)
        if success:
            return jsonify({
                'success': True,
                'message': 'Job cancelled successfully'
            })
        else:
            return jsonify({'error': 'Failed to cancel job or job not found'}), 400
    
    @app.route('/jobs/queue')
    def get_queue_status():
        """Get overall queue status."""
        return jsonify(batch_processor.get_queue_status())
    
    @app.route('/models')
    def list_models():
        """List available models."""
        if not ai_client.is_configured():
            return jsonify({'error': 'API not configured'}), 400
        
        models = ai_client.list_available_models()
        return jsonify({
            'models': models,
            'current_model': 'gemini-1.5-flash'
        })
    
    @app.route('/admin/cleanup', methods=['POST'])
    def cleanup_old_data():
        """Admin endpoint to cleanup old data."""
        data = request.get_json()
        days = data.get('days', 7)
        
        # Cleanup old jobs
        removed_jobs = batch_processor.cleanup_old_jobs(days)
        
        # Cleanup old uploaded files
        removed_files = image_processor.cleanup_old_files(days * 24)  # Convert to hours
        
        return jsonify({
            'success': True,
            'removed_jobs': removed_jobs,
            'removed_files': removed_files,
            'message': f'Cleaned up data older than {days} days'
        })
    
    @app.route('/uploads/<filename>')
    def uploaded_file(filename):
        """Serve uploaded files."""
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    
    @app.route('/results')
    def results():
        """Results display page."""
        return render_template('results.html')
    
    # Error handlers
    @app.errorhandler(413)
    def too_large(e):
        return jsonify({'error': 'File too large'}), 413
    
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def server_error(e):
        return jsonify({'error': 'Internal server error'}), 500
    
    return app

# Create and run the app
if __name__ == '__main__':
    app = create_app()
    
    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    print("Starting Image Variation Generator...")
    print(f"Upload folder: {app.config['UPLOAD_FOLDER']}")
    print(f"Max file size: {app.config['MAX_CONTENT_LENGTH'] / (1024*1024):.1f}MB")
    
    api_configured = app.config['GEMINI_API_KEY'] is not None and app.config['GEMINI_API_KEY'] != 'your_gemini_api_key_here'
    print(f"Gemini API configured: {api_configured}")
    
    if not api_configured:
        print("⚠️  WARNING: Gemini API key not configured!")
        print("   Add your API key to the .env file to enable image generation.")
        print("   Get your API key from: https://makersuite.google.com/app/apikey")
    
    app.run(debug=True, host='0.0.0.0', port=5000)